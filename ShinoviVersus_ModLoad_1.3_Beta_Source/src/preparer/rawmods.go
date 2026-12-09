package main

import (
	"archive/zip"
	"fmt"
	"io"
	"io/fs"
	"os"
	"path/filepath"
	"strings"
)

// Whole-file resources only. The index includes model, motion, physics, sound,
// shader and DLC resources beyond the original UI-focused allowlist.
func resourceExt(ext string) bool {
	switch strings.ToLower(ext) {
	case ".cat", ".gxt", ".dds", ".bin", ".cuf", ".lds", ".dat", ".txt", ".csv", ".acb", ".awb", ".acf", ".out", ".cpk", ".wav", ".ogg", ".adx", ".hca", ".usm", ".mp4", ".png", ".tga", ".jpg", ".jpeg", ".bmp", ".xml", ".json", ".fnt", ".fx", ".hlsl", ".mdl", ".anm", ".mot", ".mesh":
		return true
	}
	return false
}
func protectedDir(n string) bool {
	switch strings.ToLower(n) {
	case "modload", "cache", "logs", "save", "saves", "savedata", "save_data", "userdata", "steam", "steamapps", "steamworks", "system", "config", "configs", "settings", "backup", "backups", "mods", "plugins", "tools", "_commonredist", ".git":
		return true
	}
	return false
}
func internalDir(n string) bool {
	n = strings.ToLower(n)
	return strings.HasPrefix(n, "cache_") || protectedDir(n) || n == "avisos" || n == "loose"
}
func internalFile(n string) bool {
	n = strings.ToLower(n)
	return strings.HasPrefix(n, "preparacao_") || strings.HasPrefix(n, "runtime_") || strings.HasPrefix(n, "diagnostico_") || n == "somente_traducao_sv.txt" || n == "testar_none_sv.txt" || n == "ready"
}
func harmless(n string) bool {
	b := strings.ToLower(filepath.Base(n))
	e := strings.ToLower(filepath.Ext(b))
	switch e {
	case ".md", ".nfo", ".url", ".pdf":
		return true
	}
	for _, prefix := range []string{"readme", "leia-me", "leia_me", "license", "licence", "changelog", "credits", "creditos", "preview", "screenshot", "thumb", "sha256", "instructions", "install"} {
		if strings.HasPrefix(b, prefix) {
			switch e {
			case ".txt", ".png", ".jpg", ".jpeg", ".webp", ".gif", ".md":
				return true
			}
		}
	}
	return b == ".ds_store" || b == "thumbs.db" || b == "desktop.ini"
}
func blobRegular(p string) (fs.FileInfo, error) {
	s, e := os.Lstat(p)
	if e != nil {
		return nil, e
	}
	if !s.Mode().IsRegular() || isLink(s) || s.Size() > maxBlob {
		return nil, fail("Arquivo invalido ou maior que 8 GiB: %s", p)
	}
	return s, nil
}

// Wrapper directories are removed only when the resulting path points to an
// existing original. Flat files are resolved only when the basename is unique.
func (b *builder) target(name string) (string, error) {
	r, e := safeRel(name, "")
	if e != nil {
		return "", e
	}
	parts := strings.Split(r, "/")
	ext := strings.ToLower(filepath.Ext(r))
	if !resourceExt(ext) {
		return "", fail("Tipo de recurso recusado: %s", r)
	}
	// Do not reinterpret a protected path or an invalid font path as a wrapper.
	if protectedDir(parts[0]) && !eq(parts[0], "modload") {
		return "", fail("Pasta reservada: %s", r)
	}
	for i := 0; i < len(parts); i++ {
		if i > 0 && len(parts)-i < 2 && ext != ".cpk" {
			break
		}
		if i > 0 && (protectedDir(parts[i]) || eq(parts[i], "font_unicode2") && len(parts)-i < 3) {
			continue
		}
		candidate := strings.Join(parts[i:], "/")
		valid, err := safeRel(candidate, b.game.resource)
		if err != nil {
			if i == 0 && (eq(parts[0], "cpk") || eq(parts[0], "font_unicode2")) {
				return "", err
			}
			continue
		}
		orig, err := safePath(b.root, valid)
		if err != nil {
			return "", err
		}
		if _, err = blobRegular(orig); err == nil {
			if i > 0 {
				fmt.Fprintf(b.log, "WRAPPER %s -> %s\n", r, valid)
			}
			return valid, nil
		} else if !os.IsNotExist(err) {
			return "", err
		}
	}
	if len(parts) == 1 {
		var matches []string
		e = filepath.WalkDir(b.root, func(p string, d fs.DirEntry, err error) error {
			if err != nil {
				return err
			}
			if p == b.root {
				return nil
			}
			info, err := d.Info()
			if err != nil {
				return err
			}
			if isLink(info) {
				if d.IsDir() {
					return filepath.SkipDir
				}
				return nil
			}
			if d.IsDir() {
				if internalDir(d.Name()) {
					return filepath.SkipDir
				}
				return nil
			}
			if !eq(d.Name(), r) {
				return nil
			}
			rel, err := filepath.Rel(b.root, p)
			if err != nil {
				return err
			}
			if valid, err := safeRel(filepath.ToSlash(rel), b.game.resource); err == nil {
				if _, err = blobRegular(p); err == nil {
					matches = append(matches, valid)
				}
			}
			return nil
		})
		if e != nil {
			return "", e
		}
		if len(matches) == 1 {
			fmt.Fprintf(b.log, "NOME UNICO %s -> %s\n", r, matches[0])
			return matches[0], nil
		}
		if len(matches) > 1 {
			return "", fail("Nome ambiguo %s: %s; use caminho completo", r, strings.Join(matches, " | "))
		}
	}
	return "", fail("Original solto ausente: %s (CPK interno exige repack)", r)
}
func (b *builder) stream(rel string, size int64, open func() (io.ReadCloser, error), origin string) error {
	if size < 0 || size > maxBlob {
		return fail("Recurso maior que 8 GiB: %s", rel)
	}
	r, e := safeRel(rel, b.game.resource)
	if e != nil {
		return e
	}
	k := strings.ToLower(r)
	previous := b.seen[k]
	total := b.total + size
	if previous != "" {
		s, e := os.Stat(filepath.Join(b.stage, filepath.FromSlash(previous)))
		if e != nil {
			return e
		}
		total -= s.Size()
	}
	if total > maxTotal {
		return fail("Limite de cache 16 GiB")
	}
	in, e := open()
	if e != nil {
		return e
	}
	defer in.Close()
	dst := filepath.Join(b.stage, filepath.FromSlash(r))
	if e = os.MkdirAll(filepath.Dir(dst), 0755); e != nil {
		return e
	}
	out, e := os.CreateTemp(filepath.Dir(dst), ".part-")
	if e != nil {
		return e
	}
	tmp := out.Name()
	defer os.Remove(tmp)
	n, e := io.Copy(out, io.LimitReader(in, size+1))
	ce := out.Close()
	if e != nil {
		return e
	}
	if ce != nil {
		return ce
	}
	if n != size {
		return fail("Tamanho divergente %s", r)
	}
	if previous != "" {
		if e = os.Remove(filepath.Join(b.stage, filepath.FromSlash(previous))); e != nil {
			return e
		}
		fmt.Fprintf(b.log, "CONFLITO %s: %s -> %s\n", r, b.origins[k], origin)
	}
	if e = os.Rename(tmp, dst); e != nil {
		return e
	}
	b.total = total
	b.seen[k] = r
	b.origins[k] = origin
	fmt.Fprintf(b.log, "RECURSO INTEIRO %s (%d bytes)\n", r, size)
	return nil
}
func (b *builder) raw(name string, size int64, open func() (io.ReadCloser, error), origin string) (bool, error) {
	r, e := b.target(name)
	if e != nil {
		if harmless(name) {
			fmt.Fprintf(b.log, "METADADO IGNORADO %s\n", name)
			return false, nil
		}
		return false, e
	}
	return true, b.stream(r, size, open, origin)
}

type archiveBudget struct {
	entries int
	spooled int64
}

func (b *builder) nested(f *zip.File, origin string, depth int, budget *archiveBudget) error {
	if depth >= 4 || int64(f.UncompressedSize64) > maxTotal-budget.spooled {
		return fail("Limite de ZIP aninhado: %s", f.Name)
	}
	budget.spooled += int64(f.UncompressedSize64)
	in, e := f.Open()
	if e != nil {
		return e
	}
	defer in.Close()
	tmp, e := os.CreateTemp(filepath.Dir(b.stage), "nested-*.zip")
	if e != nil {
		return e
	}
	defer os.Remove(tmp.Name())
	defer tmp.Close()
	n, e := io.Copy(tmp, io.LimitReader(in, int64(f.UncompressedSize64)+1))
	if e != nil {
		return e
	}
	if n != int64(f.UncompressedSize64) {
		return fail("ZIP aninhado truncado")
	}
	z, e := zip.NewReader(tmp, n)
	if e != nil {
		return e
	}
	return b.archive(z, origin+"/"+f.Name, depth+1, budget)
}

// A manifest can be wrapped in a folder. No guessing between multiple manifests.
func manifestRoot(idx map[string]*zip.File) (map[string]*zip.File, error) {
	if idx["modload.json"] != nil {
		return idx, nil
	}
	prefix := ""
	for k := range idx {
		if strings.HasSuffix(k, "/modload.json") {
			if prefix != "" {
				return nil, fail("Mais de um manifesto: separe os mods")
			}
			prefix = strings.TrimSuffix(k, "modload.json")
		}
	}
	if prefix == "" {
		return idx, nil
	}
	out := map[string]*zip.File{}
	for k, v := range idx {
		if strings.HasPrefix(k, prefix) {
			out[strings.TrimPrefix(k, prefix)] = v
		} else if !harmless(k) {
			return nil, fail("Recurso fora do manifesto: %s", k)
		}
	}
	return out, nil
}
func (b *builder) input(p, name string) error {
	s, e := os.Lstat(p)
	if e != nil {
		return e
	}
	if isLink(s) {
		return fail("Link/junction recusado: %s", p)
	}
	if !s.IsDir() {
		if eq(filepath.Ext(p), ".zip") {
			return b.mod(p)
		}
		s, e = blobRegular(p)
		if e != nil {
			return e
		}
		_, e = b.raw(name, s.Size(), func() (io.ReadCloser, error) { return os.Open(p) }, name)
		return e
	}
	// Read folders in deterministic order; manifest and nested ZIP support use
	// the same validated ZIP path as ordinary archives. Temp files are removed.
	tmp, e := os.CreateTemp(filepath.Dir(b.stage), "folder-*.zip")
	if e != nil {
		return e
	}
	defer os.Remove(tmp.Name())
	defer tmp.Close()
	z := zip.NewWriter(tmp)
	count := 0
	var total int64
	direct := false
	if !eq(name, "loose") {
		if v, e := os.Stat(filepath.Join(b.root, name)); e == nil && v.IsDir() && !protectedDir(name) {
			direct = true
		}
	}
	e = filepath.WalkDir(p, func(f string, d fs.DirEntry, err error) error {
		if err != nil {
			return err
		}
		if f == p {
			return nil
		}
		info, err := d.Info()
		if err != nil {
			return err
		}
		if isLink(info) {
			return fail("Link em pasta: %s", f)
		}
		if d.IsDir() {
			return nil
		}
		if _, err = blobRegular(f); err != nil {
			return err
		}
		count++
		total += info.Size()
		if count > 20000 || total > maxTotal {
			return fail("Pasta excede limite")
		}
		rel, err := filepath.Rel(p, f)
		if err != nil {
			return err
		}
		rel = filepath.ToSlash(rel)
		if direct {
			rel = name + "/" + rel
		}
		if _, err = safeRel(rel, ""); err != nil {
			return err
		}
		w, err := z.CreateHeader(&zip.FileHeader{Name: rel, Method: zip.Store})
		if err != nil {
			return err
		}
		r, err := os.Open(f)
		if err != nil {
			return err
		}
		n, err := io.Copy(w, r)
		ce := r.Close()
		if err != nil {
			return err
		}
		if ce != nil {
			return ce
		}
		if n != info.Size() {
			return fail("Arquivo mudou durante leitura: %s", f)
		}
		return nil
	})
	if e != nil {
		z.Close()
		return e
	}
	if e = z.Close(); e != nil {
		return e
	}
	size, e := tmp.Seek(0, io.SeekEnd)
	if e != nil {
		return e
	}
	zr, e := zip.NewReader(tmp, size)
	if e != nil {
		return e
	}
	return b.archive(zr, name, 0, &archiveBudget{})
}
