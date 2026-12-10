/* Conservative SM4 pixel-shader sampler mapping. No shader bytes are changed.
   Only direct, unextended sample instructions with a single texture per sampler.
   Explicit LOD/gradients/comparison uses block that sampler. Unknown encodings
   or unsupported shader models reject the whole shader. */
typedef struct { U mask; unsigned char texture[16]; } MaterialMap;
static U dx_word(const unsigned char *p){return (U)p[0]|((U)p[1]<<8)|((U)p[2]<<16)|((U)p[3]<<24);}
static int dx_reg(U token,U type){return ((token>>12)&255u)==type&&(token>>20)==1;}
static int dxbc_material_map(const void*bytes,SZ size,MaterialMap*out){
 *out=(MaterialMap){0};if(!bytes||size<36||size>1048576)return 0;
 const unsigned char*b=bytes;U total=dx_word(b+24),chunks=dx_word(b+28);if(dx_word(b)!=0x43425844||dx_word(b+20)!=1||total!=size||!chunks||chunks>32||32+4*chunks>total)return 0;
 const unsigned char*code=0;U len=0;for(U i=0;i<chunks;i++){U p=dx_word(b+32+4*i);if(p<32+4*chunks||p>total-8)return 0;U n=dx_word(b+p+4),tag=dx_word(b+p);if(n>total-p-8)return 0;if(tag==0x52444853||tag==0x58454853){if(code||n<8||n%4)return 0;code=b+p+8;len=n/4;}}
 if(!code||dx_word(code)!=0x40||dx_word(code+4)!=len)return 0;U blocked=0,used=0;MaterialMap result={0};
 for(U pos=2;pos<len;){const unsigned char*p=code+pos*4;U tok=dx_word(p),op=tok&2047,n=(tok>>24)&127;
  if(op==53){if(len-pos<2)return 0;n=dx_word(p+4);if(n<2)return 0;} /* custom data */
  if(!n||n>len-pos||op>106)return 0;
  if(op>=69&&op<=74){if((tok>>31)||n<9)return 0;U d=dx_word(p+4),coord=dx_word(p+12),r=dx_word(p+20),s=dx_word(p+28);
   if(!(dx_reg(d,0)||dx_reg(d,2))||!(dx_reg(coord,0)||dx_reg(coord,1))||!dx_reg(r,7)||!dx_reg(s,6))return 0;
   U t=dx_word(p+24),slot=dx_word(p+32);if(t>=128||slot>=16)return 0;U bit=1u<<slot;
   if(op!=69||n!=9)blocked|=bit;else {if((used&bit)&&result.texture[slot]!=t)blocked|=bit;result.texture[slot]=(unsigned char)t;used|=bit;}
  }
  if(op==90){if(n!=3||!dx_reg(dx_word(p+4),6))return 0;U slot=dx_word(p+8);if(slot>=16)return 0;if((tok>>11)&15)blocked|=1u<<slot;}
  pos+=n;
 }
 result.mask=used&~blocked;*out=result;return result.mask!=0;
}
