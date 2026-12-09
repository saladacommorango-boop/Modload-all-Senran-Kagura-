// Shinovi ModLoad V1.3 - native, offline cache builder. Never writes game resources.
package main

import (
	"archive/zip"
	"bytes"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"io/fs"
	"os"
	"path/filepath"
	"sort"
	"strings"
)

const maxResource int64 = 512 << 20
const maxBlob int64 = 8 << 30
const maxTotal int64 = 16 << 30
const schema = "senran-modload-recursos-v1"

type profile struct{ name, exe, resource string }

var profiles = []profile{{"Shinovi Versus", "SKShinoviVersus.exe", "@shinovi"}}
var aliases = map[string]string{"SENRAN KAGURA SHINOVI VERSUS": "Shinovi Versus"}

type asset struct {
	Type       string   `json:"type"`
	Name       string   `json:"target_name"`
	Candidates []string `json:"target_candidates"`
	SourceSize int64    `json:"source_size"`
	TargetSize int64    `json:"target_size"`
	SourceSHA  string   `json:"source_sha256"`
	TargetSHA  string   `json:"target_sha256"`
	Patch      string   `json:"patch"`
	PatchSHA   string   `json:"patch_sha256"`
	ByHash     bool     `json:"resolve_by_hash"`
	Enabled    *bool    `json:"enabled_by_default"`
}
type manifest struct {
	Schema    string            `json:"schema"`
	Game      string            `json:"game"`
	Assets    []asset           `json:"assets"`
	FontPairs []json.RawMessage `json:"font_pairs,omitempty"`
}

func fail(s string, a ...any) error { return fmt.Errorf(s, a...) }
func validSHA(s string) bool        { b, e := hex.DecodeString(s); return e == nil && len(b) == 32 }
func hash(b []byte) string          { return fmt.Sprintf("%x", sha256.Sum256(b)) }
func filehash(p string) (string, error) {
	f, e := os.Open(p)
	if e != nil {
		return "", e
	}
	defer f.Close()
	h := sha256.New()
	if _, e = io.Copy(h, f); e != nil {
		return "", e
	}
	return fmt.Sprintf("%x", h.Sum(nil)), nil
}
func eq(a, b string) bool { return strings.EqualFold(a, b) }
func reserved(s string) bool {
	n := strings.ToUpper(strings.SplitN(s, ".", 2)[0])
	switch n {
	case "CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$":
		return true
	}
	return len(n) == 4 && (strings.HasPrefix(n, "COM") || strings.HasPrefix(n, "LPT")) && n[3] >= '1' && n[3] <= '9'
}
func safeRel(s, res string) (string, error) {
	s = strings.ReplaceAll(s, "\\", "/")
	parts := strings.Split(s, "/")
	for _, p := range parts {
		if p == "" || p == "." || p == ".." || strings.HasSuffix(p, ".") || strings.HasSuffix(p, " ") || reserved(p) || strings.ContainsAny(p, `<>:"|?*`) {
			return "", fail("Caminho inseguro: %q", s)
		}
		for _, c := range p {
			if c < 32 {
				return "", fail("Controle em caminho: %q", s)
			}
		}
	}
	if res != "" {
		if res != "@shinovi" {
			return "", fail("Perfil invalido")
		}
		ext := strings.ToLower(filepath.Ext(s))
		first := strings.ToLower(parts[0])
		if len(parts) < 2 && ext != ".cpk" {
			return "", fail("Caminho de recurso invalido: %s", s)
		}
		if protectedDir(first) || (first == "cpk" && ext != ".cpk") {
			return "", fail("Pasta reservada: %s", s)
		}
		if first == "font_unicode2" && (len(parts) < 3 || !(eq(parts[1], "en") || eq(parts[1], "jp"))) {
			return "", fail("Pasta de fonte invalida: %s", s)
		}
		if !resourceExt(ext) {
			return "", fail("Tipo de recurso recusado: %s", s)
		}
	}

	return strings.Join(parts, "/"), nil
}

// All descendants must be ordinary paths, no symlink/junction/reparse points.
func safePath(root, rel string) (string, error) {
	r, e := safeRel(rel, "")
	if e != nil {
		return "", e
	}
	p := root
	for _, part := range strings.Split(r, "/") {
		p = filepath.Join(p, part)
		s, e := os.Lstat(p)
		if e != nil {
			if os.IsNotExist(e) {
				continue
			}
			return "", e
		}
		if isLink(s) {
			return "", fail("Link/junction recusado: %s", p)
		}
	}
	return p, nil
}
func regular(p string) (fs.FileInfo, error) {
	s, e := os.Lstat(p)
	if e != nil {
		return nil, e
	}
	if !s.Mode().IsRegular() || isLink(s) || s.Size() > maxResource {
		return nil, fail("Arquivo invalido ou maior que 512 MiB: %s", p)
	}
	return s, nil
}
func readFile(p string) ([]byte, error) {
	if _, e := regular(p); e != nil {
		return nil, e
	}
	return os.ReadFile(p)
}
func identify(root string) (profile, error) {
	g := profiles[0]
	p, e := safePath(root, g.exe)
	if e != nil {
		return profile{}, e
	}
	if _, e = regular(p); e != nil {
		return profile{}, fail("Abra na pasta que contem %s: %v", g.exe, e)
	}
	f, e := os.Open(p)
	if e != nil {
		return profile{}, e
	}
	defer f.Close()
	dos := make([]byte, 64)
	if _, e = io.ReadFull(f, dos); e != nil || string(dos[:2]) != "MZ" {
		return profile{}, fail("EXE invalido")
	}
	off := binary.LittleEndian.Uint32(dos[60:])
	if off < 64 || off > 16<<20 {
		return profile{}, fail("Cabecalho PE invalido")
	}
	pe := make([]byte, 26)
	if _, e = f.ReadAt(pe, int64(off)); e != nil || string(pe[:4]) != "PE\x00\x00" || binary.LittleEndian.Uint16(pe[4:]) != 0x14c || binary.LittleEndian.Uint16(pe[24:]) != 0x10b {
		return profile{}, fail("Shinovi requer PE32 x86")
	}
	return g, nil
}
func strictApply(src, patch []byte, size int64) ([]byte, error) {
	if len(patch) < 13 || string(patch[:4]) != "SKD2" || size < 0 || size > maxResource || binary.LittleEndian.Uint64(patch[5:13]) != uint64(size) {
		return nil, fail("Cabecalho SDP invalido")
	}
	mode := patch[4]
	if mode != 'X' && mode != 'C' {
		return nil, fail("Modo SDP invalido")
	}
	if mode == 'X' && size != int64(len(src)) {
		return nil, fail("Tamanho XOR invalido")
	}
	out := make([]byte, 0, int(size))
	if mode == 'X' {
		out = append(out, src...)
	}
	pos := 13
	var prev uint64
	for pos < len(patch) {
		op := patch[pos]
		pos++
		switch op {
		case 'C', 'X':
			if pos+12 > len(patch) {
				return nil, fail("SDP truncado")
			}
			o := binary.LittleEndian.Uint64(patch[pos:])
			n := uint64(binary.LittleEndian.Uint32(patch[pos+8:]))
			pos += 12
			if n == 0 || o > uint64(len(src)) || n > uint64(len(src))-o {
				return nil, fail("Faixa SDP invalida")
			}
			if mode == 'X' {
				if op != 'X' || o < prev || n > uint64(len(patch)-pos) {
					return nil, fail("XOR invalido")
				}
				for i := uint64(0); i < n; i++ {
					out[o+i] ^= patch[pos+int(i)]
				}
				pos += int(n)
				prev = o + n
			} else {
				if op != 'C' || n > uint64(size-int64(len(out))) {
					return nil, fail("COPY invalido")
				}
				out = append(out, src[o:o+n]...)
			}
		case 'A':
			if mode != 'C' || pos+4 > len(patch) {
				return nil, fail("ADD invalido")
			}
			n := uint64(binary.LittleEndian.Uint32(patch[pos:]))
			pos += 4
			if n == 0 || n > uint64(len(patch)-pos) || n > uint64(size-int64(len(out))) {
				return nil, fail("Faixa ADD invalida")
			}
			out = append(out, patch[pos:pos+int(n)]...)
			pos += int(n)
		default:
			return nil, fail("Comando SDP invalido")
		}
	}
	if int64(len(out)) != size {
		return nil, fail("Tamanho final divergente")
	}
	return out, nil
}
func zipIndex(z *zip.Reader) (map[string]*zip.File, error) {
	idx := map[string]*zip.File{}
	if len(z.File) > 20000 {
		return nil, fail("ZIP com entradas demais")
	}
	for _, f := range z.File {
		if f.FileInfo().IsDir() {
			if _, e := safeRel(strings.TrimRight(f.Name, "/"), ""); e != nil {
				return nil, e
			}
			continue
		}
		r, e := safeRel(f.Name, "")
		if e != nil {
			return nil, e
		}
		key := strings.ToLower(r)
		if idx[key] != nil || !f.Mode().IsRegular() || f.UncompressedSize64 > uint64(maxBlob) {
			return nil, fail("Entrada ZIP invalida: %s", f.Name)
		}
		idx[key] = f
	}
	return idx, nil
}
func readEntry(f *zip.File, limit int64) ([]byte, error) {
	if f == nil || f.UncompressedSize64 > uint64(limit) {
		return nil, fail("Entrada ausente ou grande demais")
	}
	r, e := f.Open()
	if e != nil {
		return nil, e
	}
	defer r.Close()
	b, e := io.ReadAll(io.LimitReader(r, limit+1))
	if e != nil {
		return nil, e
	}
	if int64(len(b)) > limit || uint64(len(b)) != f.UncompressedSize64 {
		return nil, fail("Tamanho ZIP divergente")
	}
	return b, nil
}
func resolve(root string, g profile, a asset) (string, error) {
	if a.ByHash || len(a.Candidates) != 1 {
		return "", fail("Shinovi exige caminho exato (sem busca por hash): %s", a.Name)
	}
	r, e := safeRel(a.Candidates[0], g.resource)
	if e != nil {
		return "", e
	}
	if !eq(filepath.Base(r), a.Name) {
		return "", fail("Nome de recurso divergente: %s", r)
	}
	p, e := safePath(root, r)
	if e != nil {
		return "", e
	}
	if _, e = regular(p); e != nil {
		return "", fail("Original solto ausente/invalido: %s. CPK interno nao suportado nesta versao: %v", r, e)
	}
	return r, nil
}

type builder struct {
	root, stage string
	game        profile
	seen        map[string]string
	origins     map[string]string
	total       int64
	log         io.Writer
}

func (b *builder) put(rel string, data []byte, origin string) error {
	r, e := safeRel(rel, b.game.resource)
	if e != nil {
		return e
	}
	if old := b.seen[strings.ToLower(r)]; old != "" {
		s, e := os.Stat(filepath.Join(b.stage, filepath.FromSlash(old)))
		if e != nil {
			return e
		}
		b.total -= s.Size()
	}
	b.total += int64(len(data))
	if b.total > maxTotal {
		return fail("Limite total de cache 16 GiB excedido")
	}
	k := strings.ToLower(r)
	if old := b.seen[k]; old != "" {
		fmt.Fprintf(b.log, "CONFLITO %s: %s -> %s\n", r, b.origins[k], origin)
		if e = os.Remove(filepath.Join(b.stage, filepath.FromSlash(old))); e != nil {
			return e
		}
	}
	p := filepath.Join(b.stage, filepath.FromSlash(r))
	if e = os.MkdirAll(filepath.Dir(p), 0755); e != nil {
		return e
	}
	if e = os.WriteFile(p, data, 0644); e != nil {
		return e
	}
	b.seen[k] = r
	b.origins[k] = origin
	return nil
}
func applyAsset(src []byte, idx map[string]*zip.File, a asset) ([]byte, error) {
	if a.Type != "whole-file-delta" || a.SourceSize < 0 || a.TargetSize < 0 || a.SourceSize > maxResource || a.TargetSize > maxResource || !validSHA(a.SourceSHA) || !validSHA(a.TargetSHA) || !validSHA(a.PatchSHA) {
		return nil, fail("Asset SDP invalido: %s", a.Name)
	}
	if int64(len(src)) == a.TargetSize && eq(hash(src), a.TargetSHA) {
		return src, nil
	}
	if int64(len(src)) != a.SourceSize || !eq(hash(src), a.SourceSHA) {
		return nil, fail("SHA/tamanho original divergente: %s | encontrado %d bytes SHA256 %s | esperado %d bytes SHA256 %s | restaure o original pela Steam", a.Name, len(src), hash(src), a.SourceSize, a.SourceSHA)
	}
	pn, e := safeRel(a.Patch, "")
	if e != nil {
		return nil, e
	}
	patch, e := readEntry(idx[strings.ToLower(pn)], maxResource)
	if e != nil {
		return nil, e
	}
	if !eq(hash(patch), a.PatchSHA) {
		return nil, fail("SHA patch divergente: %s", a.Name)
	}
	dst, e := strictApply(src, patch, a.TargetSize)
	if e != nil {
		return nil, e
	}
	if !eq(hash(dst), a.TargetSHA) {
		return nil, fail("SHA destino divergente: %s", a.Name)
	}
	return dst, nil
}
func (b *builder) mod(p string) error {
	if _, e := blobRegular(p); e != nil {
		return e
	}
	z, e := zip.OpenReader(p)
	if e != nil {
		return e
	}
	defer z.Close()
	budget := &archiveBudget{}
	return b.archive(&z.Reader, filepath.Base(p), 0, budget)
}
func (b *builder) archive(z *zip.Reader, origin string, depth int, budget *archiveBudget) error {
	if depth > 4 {
		return fail("ZIP aninhado: profundidade maxima 4")
	}
	budget.entries += len(z.File)
	if budget.entries > 50000 {
		return fail("Limite de entradas aninhadas excedido")
	}
	idx, e := zipIndex(z)
	if e != nil {
		return e
	}
	idx, e = manifestRoot(idx)
	if e != nil {
		return e
	}

	n := 0
	if m := idx["modload.json"]; m != nil {
		raw, e := readEntry(m, 4<<20)
		if e != nil {
			return e
		}
		var mf manifest
		if e = json.Unmarshal(bytes.TrimPrefix(raw, []byte{0xef, 0xbb, 0xbf}), &mf); e != nil {
			return e
		}
		if alias := aliases[mf.Game]; alias != "" {
			mf.Game = alias
		}
		if mf.Schema != schema || mf.Game != b.game.name || mf.Assets == nil || len(mf.Assets) > 10000 {
			return fail("Manifesto incompativel: %s", origin)
		}
		seen := map[string]bool{}
		for _, a := range mf.Assets {
			if a.Enabled != nil && !*a.Enabled {
				continue
			}
			if a.Type != "whole-file-delta" || a.SourceSize < 0 || a.TargetSize < 0 || a.SourceSize > maxResource || a.TargetSize > maxResource || !validSHA(a.SourceSHA) || !validSHA(a.TargetSHA) || !validSHA(a.PatchSHA) {
				return fail("Asset SDP invalido: %s", a.Name)
			}
			r, e := resolve(b.root, b.game, a)
			if e != nil {
				return e
			}
			key := strings.ToLower(r)
			if seen[key] {
				return fail("Destino duplicado: %s", r)
			}
			seen[key] = true
			srcp, e := safePath(b.root, r)
			if e != nil {
				return e
			}
			src, e := readFile(srcp)
			if e != nil {
				return e
			}
			dst, e := applyAsset(src, idx, a)
			if e != nil {
				return fail("%s: %v", r, e)
			}
			fmt.Fprintf(b.log, "RECURSO OK %s | SHA %s\n", r, hash(dst))
			if e = b.put(r, dst, origin); e != nil {
				return e
			}
			n++
		}
		if len(mf.FontPairs) != 0 {
			return fail("Font pairs Peach Ball incompativeis com Shinovi; use delta exato")
		}

	} else {
		if len(idx) == 0 {
			return fail("ZIP vazio")
		}
		keys := make([]string, 0, len(idx))
		for k := range idx {
			keys = append(keys, k)
		}
		sort.Strings(keys)
		for _, k := range keys {
			f := idx[k]
			r, e := safeRel(f.Name, "")
			if e != nil {
				return e
			}
			if eq(filepath.Ext(r), ".zip") {
				if e = b.nested(f, origin, depth, budget); e != nil {
					return e
				}
				n++
				continue
			}
			accepted, e := b.raw(r, int64(f.UncompressedSize64), func() (io.ReadCloser, error) { return f.Open() }, origin)
			if e != nil {
				return e
			}
			if accepted {
				n++
			}
		}

	}
	fmt.Fprintf(b.log, "OK %s: %d recursos\n", origin, n)
	return nil
}

// Commit only a fully validated archive. A bad optional ZIP must never leave half a mod in the cache.
func (b *builder) merge(child *builder) error {
	projected := b.total + child.total
	for k := range child.seen {
		if old := b.seen[k]; old != "" {
			s, e := os.Stat(filepath.Join(b.stage, filepath.FromSlash(old)))
			if e != nil {
				return e
			}
			projected -= s.Size()
		}
	}
	if projected > maxTotal {
		return fail("Limite total de cache 16 GiB excedido")
	}
	keys := make([]string, 0, len(child.seen))
	for k := range child.seen {
		keys = append(keys, k)
	}
	sort.Strings(keys)
	for _, k := range keys {
		r := child.seen[k]
		if old := b.seen[k]; old != "" {
			fmt.Fprintf(b.log, "CONFLITO %s: %s -> %s\n", r, b.origins[k], child.origins[k])
			if e := os.Remove(filepath.Join(b.stage, filepath.FromSlash(old))); e != nil {
				return e
			}
		}
		dst := filepath.Join(b.stage, filepath.FromSlash(r))
		if e := os.MkdirAll(filepath.Dir(dst), 0755); e != nil {
			return e
		}
		if e := os.Rename(filepath.Join(child.stage, filepath.FromSlash(r)), dst); e != nil {
			return e
		}
		b.seen[k] = r
		b.origins[k] = child.origins[k]
	}
	b.total = projected
	return nil
}
func official(name string) bool {
	return strings.HasPrefix(strings.ToUpper(name), "SHINOVI_VERSUS_PTBR_") && eq(filepath.Ext(name), ".zip")
}
func (b *builder) isolated(ml, name string, action func(*builder) error) (bool, error) {
	stage, e := os.MkdirTemp(ml, "cache_part_")
	if e != nil {
		return false, e
	}
	defer os.RemoveAll(stage)
	child := builder{root: b.root, stage: stage, game: b.game, seen: map[string]string{}, origins: map[string]string{}, log: b.log}
	if e = action(&child); e != nil {
		fmt.Fprintf(b.log, "IGNORADO %s: %v\n", name, e)
		return false, e
	}
	if len(child.seen) == 0 {
		return false, nil
	}
	if e = b.merge(&child); e != nil {
		return false, fail("Falha de E/S ao mesclar %s: %v", name, e)
	}
	return true, nil
}
func prepare(root string, g profile, log io.Writer) error {
	ml, e := safePath(root, "modload")
	if e != nil {
		return e
	}
	if e = os.MkdirAll(ml, 0755); e != nil {
		return e
	}
	lock, e := safePath(ml, "cache_lock_sv_v001")
	if e != nil {
		return e
	}
	if e = os.Mkdir(lock, 0755); e != nil {
		return fail("Preparacao ja em andamento ou trava residual: %v", e)
	}
	defer os.Remove(lock)
	cache, e := safePath(ml, "cache_sv_v001")
	if e != nil {
		return e
	}
	ready, e := safePath(ml, "cache_sv_v001/READY")
	if e != nil {
		return e
	}
	if e = os.Remove(ready); e != nil && !os.IsNotExist(e) {
		return e
	}
	stage, e := os.MkdirTemp(ml, "cache_build_")
	if e != nil {
		return e
	}
	defer os.RemoveAll(stage)
	b := builder{root: root, stage: stage, game: g, seen: map[string]string{}, origins: map[string]string{}, log: log}
	entries, e := os.ReadDir(ml)
	if e != nil {
		return e
	}
	sort.Slice(entries, func(i, j int) bool { return strings.ToLower(entries[i].Name()) < strings.ToLower(entries[j].Name()) })
	// Optional diagnostic mode: select one exact filename; never delete or move other mods.
	selected := ""
	selpath, e := safePath(ml, "SOMENTE_TRADUCAO_SV.txt")
	if e != nil {
		return e
	}
	if _, e = os.Stat(selpath); e == nil {
		raw, e := readFile(selpath)
		if e != nil {
			return e
		}
		selected = strings.TrimSpace(string(bytes.TrimPrefix(raw, []byte{0xef, 0xbb, 0xbf})))
		if selected == "" || filepath.Base(selected) != selected || !official(selected) {
			return fail("SOMENTE_TRADUCAO_SV.txt: indique o nome exato de um ZIP oficial")
		}
		fmt.Fprintln(log, "MODO SOMENTE TRADUCAO:", selected)
	} else if !os.IsNotExist(e) {
		return e
	}
	var variants []string
	var mods []string
	for _, f := range entries {
		name := f.Name()
		ext := strings.ToLower(filepath.Ext(name))
		if f.IsDir() {
			if name == "loose" || internalDir(name) {
				continue
			}
		} else if ext != ".zip" && !resourceExt(ext) {
			continue
		} else if !f.IsDir() && ext != ".zip" && internalFile(name) {
			continue
		}
		if selected != "" && !eq(selected, name) {
			fmt.Fprintln(log, "DESATIVADO PELO MODO TESTE:", name)
			continue
		}
		fmt.Fprintln(log, "MOD ENCONTRADO:", name)
		if official(name) {
			variants = append(variants, name)
		} else {
			mods = append(mods, name)
		}
	}
	if len(variants) > 1 {
		return fail("Use somente UM ZIP oficial de traducao. Encontrados: %s. Use DIAGNOSTICO_MODLOAD.bat", strings.Join(variants, " | "))
	}
	if selected != "" && len(variants) != 1 {
		return fail("ZIP selecionado ausente: %s", selected)
	}
	mods = append(variants, mods...) // Base translation first; named mods override it.
	okCount, badCount := 0, 0
	var lastError error
	for _, name := range mods {
		p, e := safePath(ml, name)
		if e != nil {
			return e
		}
		ok, e := b.isolated(ml, name, func(ch *builder) error { return ch.input(p, name) })
		if e != nil {
			if official(name) || strings.HasPrefix(e.Error(), "Falha de E/S ao mesclar") {
				return fail("%s: %v", name, e)
			}
			badCount++
			lastError = e
			continue
		}
		if ok {
			okCount++
		}
	}
	if selected == "" {
		p, e := safePath(ml, "loose")
		if e != nil {
			return e
		}
		if _, e = os.Lstat(p); e == nil {
			ok, e := b.isolated(ml, "loose", func(ch *builder) error { return ch.input(p, "loose") })
			if e != nil {
				if strings.HasPrefix(e.Error(), "Falha de E/S ao mesclar") {
					return e
				}
				badCount++
				lastError = e
			} else if ok {
				okCount++
			}
		} else if !os.IsNotExist(e) {
			return e
		}
	}
	if badCount > 0 && okCount == 0 {
		return fail("Nenhum mod valido. %d mod(s) recusado(s); confira os motivos acima: %v", badCount, lastError)
	}
	fmt.Fprintf(log, "MODS ACEITOS %d | RECUSADOS %d\n", okCount, badCount)
	if len(mods) == 0 && okCount == 0 {
		fmt.Fprintln(log, "AVISO: Nenhum mod encontrado. Jogo original.")
	}

	// Keep old cache disabled until an entirely new cache is available. No game files written.
	old, e := os.MkdirTemp(ml, "cache_old_")
	if e != nil {
		return e
	}
	if e = os.Remove(old); e != nil {
		return e
	}
	hadOld := false
	if _, e = os.Lstat(cache); e == nil {
		if e = os.Rename(cache, old); e != nil {
			return e
		}
		hadOld = true
	} else if !os.IsNotExist(e) {
		return e
	}
	if e = os.Rename(stage, cache); e != nil {
		if hadOld {
			_ = os.Rename(old, cache)
		}
		return e
	}
	if e = os.WriteFile(filepath.Join(cache, "READY"), []byte("Shinovi ModLoad V001\n"), 0644); e != nil {
		return e
	}
	if hadOld {
		if e = os.RemoveAll(old); e != nil {
			fmt.Fprintln(log, "AVISO: cache anterior nao removido:", e)
		}
	}
	fmt.Fprintf(log, "TOTAL %d recursos no cache\n", len(b.seen))
	return nil
}
func run(root string) error {
	r, e := filepath.Abs(root)
	if e != nil {
		return e
	}
	r, e = filepath.EvalSymlinks(r)
	if e != nil {
		return e
	}
	g, e := identify(r)
	if e != nil {
		return e
	}
	ml, e := safePath(r, "modload")
	if e != nil {
		return e
	}
	if e = os.MkdirAll(ml, 0755); e != nil {
		return e
	}
	logp, e := safePath(ml, "preparacao_sv_v001.log")
	if e != nil {
		return e
	}
	f, e := os.Create(logp)
	if e != nil {
		return e
	}
	defer f.Close()
	fmt.Fprintln(f, "Shinovi ModLoad V1.3 -", g.name)
	fmt.Fprintln(f, "RAIZ:", r)
	e = prepare(r, g, f)
	if e != nil {
		fmt.Fprintln(f, "ERRO:", e)
	}
	return e
}
func main() {
	if len(os.Args) != 2 {
		os.Exit(2)
	}
	if e := run(os.Args[1]); e != nil {
		if !errors.Is(e, os.ErrNotExist) {
			fmt.Fprintln(os.Stderr, e)
		}
		os.Exit(1)
	}
}
