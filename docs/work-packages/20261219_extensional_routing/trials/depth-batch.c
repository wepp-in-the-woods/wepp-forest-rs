#include <immintrin.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
extern __m256d _ZGVcN4v_asinh(__m256d);
extern __m256d _ZGVcN4vv_pow(__m256d,__m256d);
typedef struct { float focal,slope,rough,q,expected; } Row;
static int four(const Row *r,float *out){
    __m256d f=_mm256_set_pd(r[3].focal,r[2].focal,r[1].focal,r[0].focal);
    __m256d slope=_mm256_set_pd(r[3].slope,r[2].slope,r[1].slope,r[0].slope);
    __m256d rough=_mm256_set_pd(r[3].rough,r[2].rough,r[1].rough,r[0].rough);
    __m256d q=_mm256_set_pd(r[3].q,r[2].q,r[1].q,r[0].q);
    __m256d scale=_mm256_div_pd(_mm256_sqrt_pd(slope),rough);
    __m256d one=_mm256_set1_pd(1.),y=one;
    for(int k=0;k<32;k++){
        __m256d area=_mm256_mul_pd(_mm256_mul_pd(_mm256_set1_pd(8./3.),y),_mm256_sqrt_pd(_mm256_mul_pd(f,y)));
        __m256d per=_mm256_mul_pd(_mm256_set1_pd(2.),_mm256_add_pd(_mm256_sqrt_pd(_mm256_mul_pd(y,_mm256_add_pd(f,y))),_mm256_mul_pd(f,_ZGVcN4v_asinh(_mm256_sqrt_pd(_mm256_div_pd(y,f))))));
        __m256d ratio=_mm256_div_pd(q,_mm256_mul_pd(_mm256_mul_pd(scale,area),_ZGVcN4vv_pow(_mm256_div_pd(area,per),_mm256_set1_pd(2./3.))));
        __m256d err=_mm256_andnot_pd(_mm256_set1_pd(-0.0),_mm256_sub_pd(ratio,one));
        __m256d done=_mm256_cmp_pd(err,_mm256_set1_pd(1e-8),_CMP_LE_OQ);
        if(_mm256_movemask_pd(done)==15){_mm_storeu_ps(out,_mm256_cvtpd_ps(y));return 1;}
        y=_mm256_blendv_pd(_mm256_mul_pd(y,_mm256_sqrt_pd(ratio)),y,done);
    }
    return 0;
}
int trial_depth4(float f,float s,float rough,const float *q,float *y){
 Row r[4];for(int i=0;i<4;i++)r[i]=(Row){f,s,rough,q[i],0};return four(r,y);
}
