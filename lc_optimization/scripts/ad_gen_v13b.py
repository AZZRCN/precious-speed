# -*- coding: utf-8 -*-
"""v13b: unroll parseLimbs 2x with the proven 16-digit SSE chain."""
src = open(r"E:\lc_boost\work\adddec_v10.cpp", encoding="latin-1").read()
old = """        while (end - s >= 16) {
            end -= 16;
            __m128i d = _mm_sub_epi8(_mm_loadu_si128((const __m128i *)end), k0);
            __m128i t1 = _mm_maddubs_epi16(d, k01);
            __m128i t2 = _mm_madd_epi16(t1, k100);
            t2 = _mm_shuffle_epi32(t2, _MM_SHUFFLE(0, 1, 2, 3));
            _mm_storeu_si128((__m128i *)(out + n), t2);
            n += 4;
        }"""
assert old in src, "parseLimbs loop"
new = """        while (end - s >= 32) {
            const char *eA = end - 16, *eB = end - 32;
            __m128i dA = _mm_sub_epi8(_mm_loadu_si128((const __m128i *)eA), k0);
            __m128i dB = _mm_sub_epi8(_mm_loadu_si128((const __m128i *)eB), k0);
            __m128i tA = _mm_madd_epi16(_mm_maddubs_epi16(dA, k01), k100);
            __m128i tB = _mm_madd_epi16(_mm_maddubs_epi16(dB, k01), k100);
            tA = _mm_shuffle_epi32(tA, _MM_SHUFFLE(0, 1, 2, 3));
            tB = _mm_shuffle_epi32(tB, _MM_SHUFFLE(0, 1, 2, 3));
            _mm_storeu_si128((__m128i *)(out + n), tA);
            _mm_storeu_si128((__m128i *)(out + n + 4), tB);
            n += 8;
            end -= 32;
        }
        while (end - s >= 16) {
            end -= 16;
            __m128i d = _mm_sub_epi8(_mm_loadu_si128((const __m128i *)end), k0);
            __m128i t1 = _mm_maddubs_epi16(d, k01);
            __m128i t2 = _mm_madd_epi16(t1, k100);
            t2 = _mm_shuffle_epi32(t2, _MM_SHUFFLE(0, 1, 2, 3));
            _mm_storeu_si128((__m128i *)(out + n), t2);
            n += 4;
        }"""
src = src.replace(old, new, 1)
open(r"E:\lc_boost\work\adddec_v13b.cpp", "w", encoding="latin-1").write(src)
print("v13b written")
