//go:build !windows

package main

import (
	"io/fs"
	"os"
)

func isLink(s fs.FileInfo) bool { return s.Mode()&os.ModeSymlink != 0 }
