#include <stdio.h>
#include <stdlib.h>
typedef unsigned U;typedef unsigned long long SZ;
#include "dxbc_map.h"
#include "cutout_map.h"
int main(int argc,char**argv){if(argc!=2)return 2;FILE*f=fopen(argv[1],"rb");if(!f)return 2;if(fseek(f,0,SEEK_END))return 2;long len=ftell(f);if(len<36||len>256*1024*1024)return 2;rewind(f);unsigned char*b=malloc(len);if(!b||fread(b,1,len,f)!=(size_t)len)return 2;fclose(f);U counts[5]={0};for(long i=0;i+36<=len;i++){if(dx_word(b+i)!=0x43425844)continue;U size=dx_word(b+i+24),chunks=dx_word(b+i+28);if(dx_word(b+i+20)!=1||size<36||size>len-i||!chunks||chunks>32||32+4*chunks>size)continue;U n=cutout_targets(b+i,size);if(n){unsigned long long h=14695981039346656037ull;for(U k=0;k<size;k++)h=(h^b[i+k])*1099511628211ull;counts[n]++;printf("candidate MRT%u hash=0x%016llX bytes=%u\n",n,h,size);}i+=size-1;}printf("%s: candidates MRT1=%u MRT2=%u MRT4=%u\n",argv[1],counts[1],counts[2],counts[4]);free(b);return 0;}
