package main

import (
	"archive/zip"
	"bytes"
	"encoding/binary"
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func put(t *testing.T, p string, b []byte) {
	t.Helper()
	if e := os.MkdirAll(filepath.Dir(p), 0755); e != nil {
		t.Fatal(e)
	}
	if e := os.WriteFile(p, b, 0644); e != nil {
		t.Fatal(e)
	}
}
func get(t *testing.T, p string) []byte {
	t.Helper()
	b, e := os.ReadFile(p)
	if e != nil {
		t.Fatal(e)
	}
	return b
}
func fixture(t *testing.T) (string, string, []byte) {
	t.Helper()
	r := t.TempDir()
	exe := make([]byte, 128)
	copy(exe, "MZ")
	binary.LittleEndian.PutUint32(exe[60:], 64)
	copy(exe[64:], "PE\x00\x00")
	binary.LittleEndian.PutUint16(exe[68:], 0x14c)
	binary.LittleEndian.PutUint16(exe[88:], 0x10b)
	put(t, filepath.Join(r, "SKShinoviVersus.exe"), exe)
	p := filepath.Join(r, "text", "text_unicode.cat")
	src := []byte("original text")
	put(t, p, src)
	if e := os.MkdirAll(filepath.Join(r, "modload"), 0755); e != nil {
		t.Fatal(e)
	}
	return r, p, src
}
func addPatch(b []byte) []byte {
	p := make([]byte, 18)
	copy(p, "SKD2C")
	binary.LittleEndian.PutUint64(p[5:], uint64(len(b)))
	p[13] = 'A'
	binary.LittleEndian.PutUint32(p[14:], uint32(len(b)))
	return append(p, b...)
}
func writeZIP(t *testing.T, p string, entries map[string][]byte) {
	t.Helper()
	f, e := os.Create(p)
	if e != nil {
		t.Fatal(e)
	}
	z := zip.NewWriter(f)
	for n, d := range entries {
		w, e := z.Create(n)
		if e != nil {
			t.Fatal(e)
		}
		if _, e = w.Write(d); e != nil {
			t.Fatal(e)
		}
	}
	if e = z.Close(); e != nil {
		t.Fatal(e)
	}
	if e = f.Close(); e != nil {
		t.Fatal(e)
	}
}
func pack(t *testing.T, r, name string, src, dst []byte) {
	t.Helper()
	p := addPatch(dst)
	a := asset{Type: "whole-file-delta", Name: "text_unicode.cat", Candidates: []string{"text/text_unicode.cat"}, SourceSize: int64(len(src)), TargetSize: int64(len(dst)), SourceSHA: hash(src), TargetSHA: hash(dst), Patch: "patches/a.sdp", PatchSHA: hash(p)}
	m, _ := json.Marshal(manifest{Schema: schema, Game: "Shinovi Versus", Assets: []asset{a}})
	writeZIP(t, filepath.Join(r, "modload", name), map[string][]byte{"modload.json": m, a.Patch: p})
}
func cached(r string) string {
	return filepath.Join(r, "modload", "cache_sv_v001", "text", "text_unicode.cat")
}
func noReady(t *testing.T, r string) {
	t.Helper()
	if _, e := os.Stat(filepath.Join(r, "modload", "cache_sv_v001", "READY")); !os.IsNotExist(e) {
		t.Fatal("READY present")
	}
}
func TestDeltaAndRemoval(t *testing.T) {
	r, p, src := fixture(t)
	dst := []byte("translated content")
	pack(t, r, "a.zip", src, dst)
	if e := run(r); e != nil {
		t.Fatal(e)
	}
	if !bytes.Equal(get(t, cached(r)), dst) || !bytes.Equal(get(t, p), src) {
		t.Fatal("mismatch")
	}
	if e := os.Remove(filepath.Join(r, "modload", "a.zip")); e != nil {
		t.Fatal(e)
	}
	if e := run(r); e != nil {
		t.Fatal(e)
	}
	if _, e := os.Stat(cached(r)); !os.IsNotExist(e) {
		t.Fatal("stale cache")
	}
}
func TestWrongBase(t *testing.T) {
	r, p, src := fixture(t)
	pack(t, r, "a.zip", src, []byte("translated"))
	if e := run(r); e != nil {
		t.Fatal(e)
	}
	put(t, p, []byte("wrong base"))
	if e := run(r); e == nil {
		t.Fatal("accepted wrong base")
	}
	noReady(t, r)
	if string(get(t, p)) != "wrong base" {
		t.Fatal("original modified")
	}
}
func TestAlreadyPatched(t *testing.T) {
	r, p, src := fixture(t)
	dst := []byte("translated")
	pack(t, r, "a.zip", src, dst)
	put(t, p, dst)
	if e := run(r); e != nil {
		t.Fatal(e)
	}
	if !bytes.Equal(get(t, cached(r)), dst) || !bytes.Equal(get(t, p), dst) {
		t.Fatal("wrong patched data")
	}
}
func TestPriority(t *testing.T) {
	r, p, src := fixture(t)
	pack(t, r, "a.zip", src, []byte("first"))
	writeZIP(t, filepath.Join(r, "modload", "z.zip"), map[string][]byte{"text/text_unicode.cat": []byte("second")})
	if e := run(r); e != nil {
		t.Fatal(e)
	}
	if string(get(t, cached(r))) != "second" {
		t.Fatal("zip priority")
	}
	put(t, filepath.Join(r, "modload", "loose", "text", "text_unicode.cat"), []byte("loose"))
	if e := run(r); e != nil {
		t.Fatal(e)
	}
	if string(get(t, cached(r))) != "loose" || !bytes.Equal(get(t, p), src) {
		t.Fatal("loose priority")
	}
}
func TestTraversalAndExecutables(t *testing.T) {
	for _, n := range []string{"../escape.bin", "text/../escape.bin", "text/test.dll", "text/CON.txt", "text/text_unicode.cat:stream", "save/test.bin", "font_unicode2/other/test.bin", "cpk/script.cpk"} {
		t.Run(n, func(t *testing.T) {
			r, _, _ := fixture(t)
			writeZIP(t, filepath.Join(r, "modload", "bad.zip"), map[string][]byte{n: []byte("bad")})
			if e := run(r); e == nil {
				t.Fatal("accepted invalid archive")
			}
			noReady(t, r)
		})
	}
}
func TestMissingLooseOriginal(t *testing.T) {
	r, p, src := fixture(t)
	pack(t, r, "a.zip", src, []byte("translated"))
	os.Remove(p)
	if e := run(r); e == nil || !strings.Contains(e.Error(), "CPK interno nao suportado") {
		t.Fatal(e)
	}
	noReady(t, r)
}
func TestVariants(t *testing.T) {
	r, _, src := fixture(t)
	pack(t, r, "SHINOVI_VERSUS_PTBR_MODLOAD_V001_COMPLETO.zip", src, []byte("one"))
	if e := run(r); e != nil {
		t.Fatal(e)
	}
	pack(t, r, "SHINOVI_VERSUS_PTBR_MODLOAD_V001_SEM_TEXTURAS.zip", src, []byte("two"))
	if e := run(r); e == nil {
		t.Fatal("accepted both variants")
	}
	noReady(t, r)
}
func TestWrongArchitecture(t *testing.T) {
	r, _, _ := fixture(t)
	p := filepath.Join(r, "SKShinoviVersus.exe")
	b := get(t, p)
	binary.LittleEndian.PutUint16(b[68:], 0x8664)
	put(t, p, b)
	if _, e := identify(r); e == nil {
		t.Fatal("accepted x64")
	}
}
func TestFontPath(t *testing.T) {
	r, _, _ := fixture(t)
	p := "font_unicode2/en/font_size_data.bin"
	put(t, filepath.Join(r, p), []byte("base"))
	writeZIP(t, filepath.Join(r, "modload", "f.zip"), map[string][]byte{p: []byte("metrics")})
	if e := run(r); e != nil {
		t.Fatal(e)
	}
	if string(get(t, filepath.Join(r, "modload", "cache_sv_v001", p))) != "metrics" {
		t.Fatal("font not cached")
	}
}
func TestPatchBounds(t *testing.T) {
	p := addPatch([]byte("abc"))
	if b, e := strictApply(nil, p, 3); e != nil || string(b) != "abc" {
		t.Fatal(e)
	}
	for _, bad := range [][]byte{p[:len(p)-1], append(append([]byte{}, p...), '?'), append([]byte("SKD2X"), make([]byte, 8)...)} {
		if _, e := strictApply(nil, bad, 3); e == nil {
			t.Fatal("invalid patch accepted")
		}
	}
}
func TestLink(t *testing.T) {
	r, p, _ := fixture(t)
	if e := os.Symlink(p, filepath.Join(r, "text", "link.cat")); e != nil {
		t.Skip(e)
	}
	writeZIP(t, filepath.Join(r, "modload", "f.zip"), map[string][]byte{"text/link.cat": []byte("bad")})
	if e := run(r); e == nil {
		t.Fatal("accepted symlink")
	}
	noReady(t, r)
}

func TestOptionalBadArchiveDoesNotDisableTranslation(t *testing.T) {
	r, p, src := fixture(t)
	pack(t, r, "SHINOVI_VERSUS_PTBR_MODLOAD_V1.1_COMPLETO.zip", src, []byte("translated"))
	// One valid resource precedes an invalid one, so this tests rollback, not just rejection.
	put(t, filepath.Join(r, "2D", "a.cat"), []byte("original art"))
	writeZIP(t, filepath.Join(r, "modload", "zz_bad.zip"), map[string][]byte{"2D/a.cat": []byte("bad art"), "zzz.dll": []byte("forbidden")})
	if e := run(r); e != nil {
		t.Fatal(e)
	}
	if string(get(t, cached(r))) != "translated" || !bytes.Equal(get(t, p), src) {
		t.Fatal("translation lost")
	}
	if _, e := os.Stat(filepath.Join(r, "modload", "cache_sv_v001", "2D", "a.cat")); !os.IsNotExist(e) {
		t.Fatal("partial bad mod leaked")
	}
	if !strings.Contains(string(get(t, filepath.Join(r, "modload", "preparacao_sv_v001.log"))), "IGNORADO zz_bad.zip") {
		t.Fatal("missing rejection log")
	}
}
func TestIsolationModeKeepsBothVariants(t *testing.T) {
	r, _, src := fixture(t)
	a := "SHINOVI_VERSUS_PTBR_MODLOAD_V1.1_COMPLETO.zip"
	b := "SHINOVI_VERSUS_PTBR_MODLOAD_V1.1_SEM_TEXTURAS.zip"
	pack(t, r, a, src, []byte("complete"))
	pack(t, r, b, src, []byte("no textures"))
	if e := run(r); e == nil {
		t.Fatal("both variants accepted")
	}
	noReady(t, r)
	put(t, filepath.Join(r, "modload", "SOMENTE_TRADUCAO_SV.txt"), []byte(b+"\n"))
	if e := run(r); e != nil {
		t.Fatal(e)
	}
	if string(get(t, cached(r))) != "no textures" {
		t.Fatal("wrong selection")
	}
	for _, n := range []string{a, b} {
		if _, e := os.Stat(filepath.Join(r, "modload", n)); e != nil {
			t.Fatal("ZIP removed")
		}
	}
}
func TestExtendedResourcePaths(t *testing.T) {
	r, _, _ := fixture(t)
	p := "character/example/model.cat"
	put(t, filepath.Join(r, p), []byte("original"))
	writeZIP(t, filepath.Join(r, "modload", "character.zip"), map[string][]byte{p: []byte("modded")})
	if e := run(r); e != nil {
		t.Fatal(e)
	}
	if string(get(t, filepath.Join(r, "modload", "cache_sv_v001", p))) != "modded" {
		t.Fatal("missing extended resource")
	}
	for _, p := range []string{"save_data/x.cat", "steam/x.dds", "modload/x.cat", "cpk/x.cat", "character/x.exe", "font_unicode2/other/x.cat"} {
		if _, e := safeRel(p, "@shinovi"); e == nil {
			t.Fatal("accepted " + p)
		}
	}
}
func TestInvalidOfficialAlwaysFails(t *testing.T) {
	r, _, src := fixture(t)
	pack(t, r, "SHINOVI_VERSUS_PTBR_MODLOAD_V1.1_COMPLETO.zip", []byte("wrong base"), []byte("translated"))
	pack(t, r, "aaa.zip", src, []byte("other mod"))
	if e := run(r); e == nil {
		t.Fatal("invalid official silently skipped")
	}
	noReady(t, r)
}

func TestV13WrappedNestedFolderAndResourceTypes(t *testing.T) {
	r, p, src := fixture(t)
	ml := filepath.Join(r, "modload")
	c := filepath.Join(ml, "cache_sv_v001")
	for _, n := range []string{"model/body.cat", "motion/a.bin", "sound/a.acb", "sound/b.awb", "sound/config.acf", "shader/a.out", "physics/a.bin", "cpk/full.cpk", "full.cpk", "2D/a.gxt"} {
		put(t, filepath.Join(r, n), []byte("original"))
	}
	officialName := "SHINOVI_VERSUS_PTBR_MODLOAD_V1.2_COMPLETO.zip"
	pack(t, r, officialName, src, []byte("base translation"))
	nested := filepath.Join(t.TempDir(), "inner.zip")
	writeZIP(t, nested, map[string][]byte{"Another wrapper/sound/b.awb": []byte("AWB"), "motion/a.bin": []byte("MOTION")})
	writeZIP(t, filepath.Join(ml, "01_mixed.zip"), map[string][]byte{"Release Name/model/body.cat": []byte("MODEL"), "sound/a.acb": []byte("ACB"), "sound/config.acf": []byte("ACF"), "shader/a.out": []byte("SHADER"), "Inner.zip": get(t, nested), "readme.txt": []byte("instructions"), "preview.png": []byte("preview")})
	put(t, filepath.Join(ml, "Folder Mod", "physics", "a.bin"), []byte("PHYSICS"))
	put(t, filepath.Join(ml, "Folder Mod", "text", "text_unicode.cat"), []byte("folder override"))
	put(t, filepath.Join(ml, "2D", "a.gxt"), []byte("DIRECT"))
	put(t, filepath.Join(ml, "cpk", "full.cpk"), []byte("FULLCPK"))
	put(t, filepath.Join(ml, "full.cpk"), []byte("ROOTCPK"))
	put(t, filepath.Join(ml, "loose", "model", "body.cat"), []byte("LOOSE"))
	if e := run(r); e != nil {
		t.Fatal(e)
	}
	for n, want := range map[string]string{"model/body.cat": "LOOSE", "motion/a.bin": "MOTION", "sound/a.acb": "ACB", "sound/b.awb": "AWB", "sound/config.acf": "ACF", "shader/a.out": "SHADER", "physics/a.bin": "PHYSICS", "cpk/full.cpk": "FULLCPK", "full.cpk": "ROOTCPK", "2D/a.gxt": "DIRECT", "text/text_unicode.cat": "folder override"} {
		if string(get(t, filepath.Join(c, n))) != want {
			t.Fatal(n)
		}
	}
	if !bytes.Equal(get(t, p), src) {
		t.Fatal("original changed")
	}
	if _, e := os.Stat(filepath.Join(c, "readme.txt")); !os.IsNotExist(e) {
		t.Fatal("readme copied")
	}
}
func TestV13FlatUniqueAndAmbiguous(t *testing.T) {
	r, _, _ := fixture(t)
	ml := filepath.Join(r, "modload")
	put(t, filepath.Join(r, "model", "body.cat"), []byte("original"))
	put(t, filepath.Join(ml, "body.cat"), []byte("mod"))
	if e := run(r); e != nil {
		t.Fatal(e)
	}
	if string(get(t, filepath.Join(ml, "cache_sv_v001", "model", "body.cat"))) != "mod" {
		t.Fatal("flat missing")
	}
	put(t, filepath.Join(r, "model", "other", "body.cat"), []byte("other"))
	if e := run(r); e == nil {
		t.Fatal("ambiguous accepted")
	}
	noReady(t, r)
}
func TestV13WrappedAndExtractedManifest(t *testing.T) {
	r, _, src := fixture(t)
	ml := filepath.Join(r, "modload")
	dst := []byte("wrapped")
	p := addPatch(dst)
	a := asset{Type: "whole-file-delta", Name: "text_unicode.cat", Candidates: []string{"text/text_unicode.cat"}, SourceSize: int64(len(src)), TargetSize: int64(len(dst)), SourceSHA: hash(src), TargetSHA: hash(dst), Patch: "patches/a.sdp", PatchSHA: hash(p)}
	m, _ := json.Marshal(manifest{Schema: schema, Game: "Shinovi Versus", Assets: []asset{a}})
	z := filepath.Join(ml, "wrapped.zip")
	writeZIP(t, z, map[string][]byte{"Pack/modload.json": m, "Pack/patches/a.sdp": p, "README.md": []byte("info")})
	if e := run(r); e != nil {
		t.Fatal(e)
	}
	if string(get(t, cached(r))) != "wrapped" {
		t.Fatal("wrapper manifest")
	}
	os.Remove(z)
	put(t, filepath.Join(ml, "Extracted", "modload.json"), m)
	put(t, filepath.Join(ml, "Extracted", "patches", "a.sdp"), p)
	if e := run(r); e != nil {
		t.Fatal(e)
	}
	if string(get(t, cached(r))) != "wrapped" {
		t.Fatal("folder manifest")
	}
}
func TestV13NestedRollback(t *testing.T) {
	r, _, src := fixture(t)
	ml := filepath.Join(r, "modload")
	pack(t, r, "SHINOVI_VERSUS_PTBR_MODLOAD_V1.2_COMPLETO.zip", src, []byte("translation"))
	put(t, filepath.Join(r, "model", "a.cat"), []byte("original"))
	inner := filepath.Join(t.TempDir(), "inner.zip")
	writeZIP(t, inner, map[string][]byte{"../escape.cat": []byte("bad")})
	writeZIP(t, filepath.Join(ml, "bad.zip"), map[string][]byte{"model/a.cat": []byte("bad"), "z.zip": get(t, inner)})
	if e := run(r); e != nil {
		t.Fatal(e)
	}
	if string(get(t, cached(r))) != "translation" {
		t.Fatal("translation lost")
	}
	if _, e := os.Stat(filepath.Join(ml, "cache_sv_v001", "model", "a.cat")); !os.IsNotExist(e) {
		t.Fatal("partial nested leaked")
	}
}
