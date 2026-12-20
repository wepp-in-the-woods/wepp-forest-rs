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
static float scalar(Row r) {
    double f=r.focal,scale=sqrt(r.slope)/r.rough,y=1.;
    for(int k=0;k<32;k++){
        double area=(8./3.)*y*sqrt(f*y);
        double per=2.*(sqrt(y*(f+y))+f*asinh(sqrt(y/f)));
        double ratio=r.q/(scale*area*pow(area/per,2./3.));
        if(fabs(ratio-1.)<=1e-8)return (float)y;
        y*=sqrt(ratio);
    }
    abort();
}
static void four(const Row *r,float *out){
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
        if(_mm256_movemask_pd(done)==15){_mm_storeu_ps(out,_mm256_cvtpd_ps(y));return;}
        y=_mm256_blendv_pd(_mm256_mul_pd(y,_mm256_sqrt_pd(ratio)),y,done);
    }
    abort();
}
int main(int argc,char **argv) {
    if(argc!=3)return 2;
    FILE *f=fopen(argv[1],"rb");if(!f)return 2;
    fseek(f,0,SEEK_END);long n=ftell(f)/sizeof(Row);rewind(f);
    Row *rows=malloc(n*sizeof(Row));if(!rows||fread(rows,sizeof(Row),n,f)!=(size_t)n)return 2;fclose(f);
    float *values=malloc(n*sizeof(float)); if(!values)return 2;
    struct timespec a,b;clock_gettime(CLOCK_MONOTONIC,&a);
    int vector=atoi(argv[2]);unsigned long wrong=0;double sum=0;
    for(int trial=0;trial<5;trial++){
        long i=0;
        if(vector)for(;i+4<=n;i+=4)four(rows+i,values+i);
        for(;i<n;i++)values[i]=scalar(rows[i]);
        for(i=0;i<n;i++){if(trial==0&&memcmp(values+i,&rows[i].expected,4))wrong++;sum+=values[i];}
    }
    clock_gettime(CLOCK_MONOTONIC,&b);
    printf("vector=%d rows=%ld mismatches=%lu seconds=%.6f checksum=%.17g\n",vector,n,wrong,(b.tv_sec-a.tv_sec)+(b.tv_nsec-a.tv_nsec)*1e-9,sum);
    free(rows);free(values);
}
