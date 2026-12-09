//go:build windows

package main

import (
	"io/fs"
	"os"
	"syscall"
)

func isLink(s fs.FileInfo) bool {
	if s.Mode()&os.ModeSymlink != 0 {
		return true
	}
	if a, ok := s.Sys().(*syscall.Win32FileAttributeData); ok {
		return a.FileAttributes&syscall.FILE_ATTRIBUTE_REPARSE_POINT != 0
	}
	return false
}
