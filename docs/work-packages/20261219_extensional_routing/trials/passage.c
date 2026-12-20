// Private Ivy Bridge/Linux trial. Four independent grain classes per call.
#include <immintrin.h>
extern __m256d _ZGVcN4v_exp(__m256d);
extern __m256d _ZGVcN4v_expm1(__m256d);
void passage4(const double *fall, double area, double q, double mix, double *head, double *side) {
    __m256d f=_mm256_loadu_pd(fall), zero=_mm256_setzero_pd(), one=_mm256_set1_pd(1.);
    if(area==0.){_mm256_storeu_pd(head,one);_mm256_storeu_pd(side,one);return;}
    __m256d x=_mm256_mul_pd(_mm256_mul_pd(_mm256_set1_pd(area/q), f),
                              _mm256_div_pd(f,_mm256_add_pd(f,_mm256_set1_pd(mix))));
    __m256d neg=_mm256_sub_pd(zero,x);
    __m256d empty=_mm256_or_pd(_mm256_cmp_pd(f,zero,_CMP_EQ_OQ),_mm256_cmp_pd(x,zero,_CMP_EQ_OQ));
    __m256d a=_ZGVcN4v_exp(neg);
    __m256d b=_mm256_div_pd(_mm256_sub_pd(zero,_ZGVcN4v_expm1(neg)),x);
    _mm256_storeu_pd(head,_mm256_blendv_pd(a,one,empty));_mm256_storeu_pd(side,_mm256_blendv_pd(b,one,empty));
}
