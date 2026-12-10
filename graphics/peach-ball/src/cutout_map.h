/* Narrow SM4.0 heuristic: a low-alpha GE/discard followed by a MOV of the
   same, unchanged scalar to SV_Target0.a. Reject control flow and unfamiliar
   instructions between the comparison and final output. Not material proof. */
static int cut_dest(U t){return !(t&0x80000000u)&&(t&3)==2&&((t>>2)&3)==0&&dx_reg(t,(t>>12)&255u);}
static int cut_single_dest(U op){switch(op){case 0:case 1:case 14:case 15:case 16:case 17:case 24:case 25:case 26:case 27:case 28:case 29:case 30:case 32:case 33:case 34:case 35:case 36:case 37:case 39:case 40:case 41:case 42:case 43:case 45:case 46:case 47:case 49:case 50:case 51:case 52:case 54:case 55:case 56:case 57:case 59:case 60:case 61:case 64:case 65:case 66:case 67:case 68:case 69:case 70:case 71:case 72:case 73:case 74:case 75:case 79:case 80:case 83:case 84:case 85:case 86:case 87:return 1;default:return 0;}}
static U cutout_targets(const void*bytes,SZ size){
 if(!bytes||size<36||size>1048576)return 0;const unsigned char*b=bytes;U total=dx_word(b+24),chunks=dx_word(b+28);if(dx_word(b)!=0x43425844||dx_word(b+20)!=1||total!=size||!chunks||chunks>32||32+4*chunks>total)return 0;
 const unsigned char*code=0,*sig=0;U len=0,sl=0;for(U i=0;i<chunks;i++){U p=dx_word(b+32+4*i);if(p<32+4*chunks||p>total-8)return 0;U n=dx_word(b+p+4),tag=dx_word(b+p);if(n>total-p-8)return 0;if(tag==0x52444853||tag==0x58454853){if(code||n<8||n%4)return 0;code=b+p+8;len=n/4;}else if(tag==0x4e47534f){if(sig||n<8)return 0;sig=b+p+8;sl=n;}}
 if(!code||!sig||dx_word(code)!=0x40||dx_word(code+4)!=len)return 0;U targets=dx_word(sig),mask=0;if(!(targets==1||targets==2||targets==4)||8+24*targets>sl)return 0;
 for(U i=0;i<targets;i++){const unsigned char*s=sig+8+24*i;U name=dx_word(s),idx=dx_word(s+4),reg=dx_word(s+16);if(name<8+24*targets||name>sl-10||idx>=targets||reg!=idx||(mask&(1u<<idx))||dx_word(s+12)!=3)return 0;const char*want="SV_Target";for(U k=0;k<10;k++)if(sig[name+k]!=(unsigned char)want[k])return 0;if(idx==0&&(s[20]&8)==0)return 0;mask|=1u<<idx;}
 U phase=0,src_type=0,src_reg=0,src_component=0,pred_reg=0,pred_component=0,found=0;
 for(U pos=2;pos<len;){const unsigned char*p=code+4*pos;U tok=dx_word(p),op=tok&2047,n=(tok>>24)&127;if(op==53){if(len-pos<2)return 0;n=dx_word(p+4);}if(!n||n>len-pos||op>106)return 0;
  if(!phase&&op==29&&n==8&&!(tok>>31)){U d=dx_word(p+4),cb=dx_word(p+12),a=dx_word(p+24),dm=(d>>4)&15;
   if(cut_dest(d)&&dx_reg(d,0)&&(dm==1||dm==2||dm==4||dm==8)&&((cb>>12)&255)==8&&(cb>>20)==2&&(cb&15)==10&&(dx_reg(a,0)||dx_reg(a,1))&&(a&15)==10){src_type=(a>>12)&255;src_reg=dx_word(p+28);src_component=(a>>4)&3;pred_reg=dx_word(p+8);pred_component=dm==1?0:dm==2?1:dm==4?2:3;if(src_type==1||src_reg!=pred_reg||src_component!=pred_component)phase=1;}}
  else if(phase==1){if(op!=13||n!=3||!(tok&0x40000)||!dx_reg(dx_word(p+4),0)||(dx_word(p+4)&15)!=10||((dx_word(p+4)>>4)&3)!=pred_component||dx_word(p+8)!=pred_reg)return 0;phase=2;}
  else if(phase>=2){if(op==62){if(n!=1||pos+n!=len||!found)return 0;return targets;}
   if(!cut_single_dest(op)||n<3||(tok>>31))return 0;U d=dx_word(p+4),dt=(d>>12)&255,dr=dx_word(p+8),dm=(d>>4)&15;if(!cut_dest(d)||!(dt==0||dt==2))return 0;
   if(dt==src_type&&dr==src_reg&&(dm&(1u<<src_component))&&!found)return 0;
   if(dt==2&&dr==0&&(dm&8)){if(found||op!=54||n!=5)return 0;U a=dx_word(p+12),ar=dx_word(p+16);if(!dx_reg(a,src_type)||ar!=src_reg)return 0;U cm=(a>>2)&3,comp=cm==2?(a>>4)&3:cm==1?(a>>10)&3:4;if(comp!=src_component)return 0;found=1;}
  }else if(op==13)return 0;
  /* Before GE, accept only declarations and simple straight-line operations. */
  if(!phase&&op!=53&&!(op>=88&&op<=106)&&!cut_single_dest(op))return 0;
  pos+=n;
 }return 0;
}
