/* Optional offline audit. Feed your own game executable; no shader export. */
#include <stdio.h>
#include <stdlib.h>
typedef unsigned U;typedef unsigned long long SZ;
#include "dxbc_map.h"
int main(int argc,char**argv){if(argc!=2)return 2;FILE*f=fopen(argv[1],"rb");if(!f)return 2;if(fseek(f,0,SEEK_END))return 2;long len=ftell(f);if(len<36||len>256*1024*1024)return 2;rewind(f);unsigned char*b=malloc(len);if(!b||fread(b,1,len,f)!=(size_t)len)return 2;fclose(f);U headers=0,mapped=0,pairs=0;for(long i=0;i+36<=len;i++){if(dx_word(b+i)!=0x43425844)continue;U size=dx_word(b+i+24),chunks=dx_word(b+i+28);if(dx_word(b+i+20)!=1||size<36||size>len-i||!chunks||chunks>32||32+4*chunks>size)continue;headers++;MaterialMap map;if(dxbc_material_map(b+i,size,&map)){mapped++;for(U s=0;s<16;s++)if(map.mask&(1u<<s))pairs++;}i+=size-1;}printf("%s: DXBC headers=%u compatible PS=%u candidate sampler pairs=%u\n",argv[1],headers,mapped,pairs);free(b);return 0;}
