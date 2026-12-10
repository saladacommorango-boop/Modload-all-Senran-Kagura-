#define main previous_test_main
#include "test_mock.c"
#undef main
int main(void){
 assert(valid_material_detail(0)==0&&valid_material_detail(25)==25&&valid_material_detail(50)==50&&valid_material_detail(51)==0&&valid_material_detail(~0u)==0);
 AASamplerDesc in={0x15,1,1,1,0,1,1,{0,0,0,0},0,7},out;
 material_af=16;material_detail=25;material_unlock=0;
 assert(material_desc(&in,8,&out)&&out.bias==-0.25f&&out.filter==0x55&&out.aniso==16&&out.maxlod==7);
 material_af=0;assert(!material_desc(&in,8,&out));material_af=16;
 in.maxlod=0;assert(!material_desc(&in,8,&out));material_unlock=1;assert(material_desc(&in,8,&out)&&out.maxlod==7&&out.bias==-0.25f);
 in.bias=-0.9f;assert(material_desc(&in,8,&out)&&out.bias==-1.0f);
 union {U u;float f;} nan={.u=0x7fc00000};in.bias=nan.f;assert(!material_desc(&in,8,&out));in.bias=0;in.minlod=nan.f;assert(!material_desc(&in,8,&out));in.minlod=0;in.maxlod=nan.f;assert(!material_desc(&in,8,&out));
 puts("PASS V020 bounded selective detail, disabled, locked and NaN rejection");return 0;
}
