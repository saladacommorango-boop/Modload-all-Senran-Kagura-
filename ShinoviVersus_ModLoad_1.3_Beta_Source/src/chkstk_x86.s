.text
.globl __chkstk
__chkstk:
    pushl %ecx
    leal 8(%esp), %ecx
    cmpl $4096, %eax
    jb 2f
1:
    subl $4096, %ecx
    testb $0, (%ecx)
    subl $4096, %eax
    cmpl $4096, %eax
    jae 1b
2:
    subl %eax, %ecx
    testb $0, (%ecx)
    movl %esp, %eax
    movl %ecx, %esp
    movl (%eax), %ecx
    pushl 4(%eax)
    retl
