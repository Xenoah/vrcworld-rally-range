// KAGAMI 8849 - every surface of the mountain.
// Written in the common subset of HLSL and GLSL: the browser preview compiles this same file.
// The including file defines KIND, KTIME, KSTATE, KSTATEB, texture access and derivatives.
#ifndef KAGAMI_CORE
#define KAGAMI_CORE

struct KIn { float3 p; float3 n; float3 cam; float2 uv; float4 col; float sh; float3 obj; };

float KHash(float2 p) { float3 q = frac(float3(p.x, p.y, p.x) * .1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
float KNoise(float2 p)
{
    float2 i = floor(p); float2 f = p - i; f = f * f * (3. - 2. * f);
    return lerp(lerp(KHash(i), KHash(i + float2(1., 0.)), f.x), lerp(KHash(i + float2(0., 1.)), KHash(i + float2(1., 1.)), f.x), f.y);
}
float KPow5(float x) { float q = x * x; return q * q * x; }
float KLum(float3 c) { return dot(c, float3(.299, .587, .114)); }
float KHigh(float y) { return saturate((y + 3200.) / 6400.); }          // 0 lake, 1 summit
float KBox(float3 d, float c, float s, float3 h, float soft)            // 1 inside a room, 0 outside
{
    float3 q = float3(d.x * c - d.z * s, d.y, d.x * s + d.z * c); float3 e = (h - abs(q)) / soft + 1.; return saturate(min(e.x, min(e.y, e.z)));
}
float3 KLamp(float3 p, float3 n, float3 l, float3 c, float r)
{
    float3 d = l - p; float q = dot(d, d); float f = saturate(1. - q / (r * r)); return c * (f * f / (1. + q * .7)) * (.35 + .65 * saturate(dot(n, d) / sqrt(q + .001) * .6 + .4));
}
#include "KagamiPlaces.cginc"

// ---------------------------------------------------------------- light and air
float3 KSunColour(float y) { return lerp(float3(3.05, 2.02, 1.18), float3(2.55, 2.12, 1.66), smoothstep(.2, .7, KHigh(y))); }
float3 KSky(float3 d, float y)
{
    float h = KHigh(y); float u = max(d.y, 0.); float s = dot(d, K_SUN); float s0 = saturate(s);
    float3 zen = lerp(float3(.070, .165, .345), float3(.022, .070, .215), h); float3 hor = lerp(float3(.47, .60, .74), float3(.33, .50, .72), h);
    float g = exp(-u * 4.2); float3 c = lerp(zen, hor, g);
    float w = s * .5 + .5; c += float3(1., .58, .28) * (.42 * exp(-u * 7.) * w * w * w + .28 * pow(s0, 9.) * g + .22 * pow(s0, 60.));
    c = lerp(c, float3(.55, .47, .57), saturate(-s) * exp(-abs(u - .10) * 13.) * .38);
    return lerp(c, hor * .72 + float3(.10, .055, .03) * w, saturate(-d.y * 2.2));
}
float3 KAmbient(float3 n, float y)
{
    float h = smoothstep(.30, .55, KHigh(y)); float3 sky = lerp(float3(.31, .40, .54), float3(.27, .39, .60), h); float3 gnd = lerp(float3(.13, .115, .085), float3(.32, .37, .45), h);
    float3 c = lerp(gnd, sky, n.y * .5 + .5); float w = dot(n, K_SUN) * .5 + .5; return c + float3(.24, .13, .06) * w * w;
}
// the sea of clouds seen from inside: w = share hidden, rgb = its light
float4 KCloudFog(float3 cam, float3 d, float L)
{
    float q = (cam.y - (K_CLOUDY - 40.)) / 78.; float v = exp(-q * q) * .016 * (.75 + .5 * KNoise(cam.xz * .004 + KTIME * .03)); float s = min(L, 900.); if (d.y > .001) s = min(s, max(K_CLOUDY + 90. - cam.y, 0.) / d.y);
    float3 c = lerp(float3(.50, .55, .62), float3(1.02, .84, .68), .25 + .5 * pow(saturate(dot(d, K_SUN) * .5 + .5), 3.) + .2 * saturate(q)); return float4(c, 1. - exp(-s * v));
}
// rgb: light scattered in on the way, a: what is left of the surface
float4 KAir(float3 cam, float3 p)
{
    float3 r = p - cam; float L = length(r) + .001; float3 d = r / L; float y0 = max(cam.y + 3200., 0.);
    float t = r.y / 2600.; float k = abs(t) > .002 ? (1. - exp(-t)) / t : 1.; float tau = L * 3.1e-5 * exp(-y0 / 2600.) * k;
    t = r.y / 190.; k = abs(t) > .002 ? (1. - exp(-clamp(t, -8., 60.))) / clamp(t, -8., 60.) : 1.; tau += L * 9.e-5 * exp(-y0 / 190.) * min(k, 8.);
    float3 c = KSky(normalize(float3(d.x, max(d.y, .0) * .35 + .02, d.z)), cam.y); float a = exp(-tau * KFAR);
    float4 fog = KCloudFog(cam, d, L);
    // drifting snow near the summit, softened by the personal setting
    float w = smoothstep(.72, 1., KHigh(cam.y)) * KSTATE.w; float sn = 1. - exp(-min(L, 1500.) * w * 9.e-4);
    c = lerp(c, float3(.74, .78, .84), sn); a *= 1. - sn; c = lerp(c, fog.rgb, fog.a); a *= 1. - fog.a; return float4(c, a);
}
float3 KTone(float3 x) { x *= .84; return saturate((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14)); }
float3 KUntone(float3 y) { y = min(y, .98); float3 a = 2.51 - 2.43 * y; float3 b = .59 * y - .03; return (b + sqrt(b * b + .56 * y * a)) / (2. * a) / .84; }   // the light behind a finished picture
#define KMIRROR(d) KUntone(KCUBE(d))
float KBelow(float3 r) { return smoothstep(-.10, .12, r.y); }
float3 KReflect(float3 r, float y) { return lerp(KAmbient(float3(0., -1., 0.), y) * .8, KSky(r, y), KBelow(r)); }

float2 KMacroUV(float3 p) { return float2((p.x + 6000.) / 12000., (p.z + 6800.) / 13800.); }
float3 KBump(float3 p, float3 n, float2 uv, float3 t)                   // tangent frame from derivatives; independent of handedness
{
    float3 a = ddx(p); float3 b = ddy(p); float2 u1 = ddx(uv); float2 u2 = ddy(uv); float3 bp = cross(b, n); float3 ap = cross(n, a); float3 T = bp * u1.x + ap * u2.x; float3 B = bp * u1.y + ap * u2.y;
    float s = max(dot(T, T), dot(B, B)); if (s < 1.e-20) return n; float k = (dot(a, bp) < 0. ? -1. : 1.) / sqrt(s); return normalize(T * (k * t.x) + B * (k * t.y) + n * t.z);
}
float3 KUnpack(float2 t, float k) { float2 q = (t * 2. - 1.) * k; return float3(q.x, q.y, sqrt(max(1. - dot(q, q), .05))); }

struct KSurf { float3 alb; float rough; float metal; float ao; float trans; float3 emi; };
float3 KLit(KSurf s, KIn i, float3 n)
{
    float3 v = normalize(i.cam - i.p); float sun = i.sh * tex2D(_KMacroN, KMacroUV(i.p)).b; float3 room = float3(1., 1., 1.); float3 lamps = float3(0., 0., 0.);
#ifdef KLOCAL
    float4 rm = KRooms(i.p); room = rm.rgb; sun *= rm.a; lamps = KLamps(i.p, n);
#endif
    float3 sc = KSunColour(i.p.y) * sun; float nl = dot(n, K_SUN); float nv = saturate(dot(n, v)) + .02; float3 dif = s.alb * (1. - s.metal); float3 f0 = lerp(float3(.04, .04, .04), s.alb, s.metal);
    float3 c = dif * (sc * saturate(nl) + (KAmbient(n, i.p.y) * room) * s.ao + lamps) + dif * sc * s.trans * saturate(-nl * .8 + .2) * (.6 + .4 * saturate(-dot(v, K_SUN)));
    float3 h = normalize(v + K_SUN); float nh = saturate(dot(n, h)); float a = max(s.rough * s.rough, .004); float a2 = a * a; float q = nh * nh * (a2 - 1.) + 1.; float sp = a2 / (q * q) * .25 / max(lerp(saturate(nl) * nv * 4., 1., .35 + a * .5), .08);
    float3 F = f0 + (1. - f0) * KPow5(1. - saturate(dot(h, v))); c += sc * saturate(nl) * F * min(sp, 60.);
    float3 r = reflect(-v, n); float3 e = lerp(KReflect(r, i.p.y), KAmbient(r, i.p.y), saturate(s.rough * 1.1)) * room + lamps * .4; float g = max(1. - s.rough, .04); c += e * s.ao * (f0 + (max(float3(g, g, g), f0) - f0) * KPow5(1. - nv));
    return c + s.emi;
}
KSurf KNew(float3 alb, float rough) { KSurf s; s.alb = alb; s.rough = rough; s.metal = 0.; s.ao = 1.; s.trans = 0.; s.emi = float3(0., 0., 0.); return s; }

// ---------------------------------------------------------------- ground
float3 KGround(KIn i, float3 n, float3 base, float soft, float near)
{
    float3 v = i.cam - i.p; float L = length(v); float f1 = exp(-L / 55.); float f2 = exp(-L / 1400.); float3 w = abs(n); w = w * w; w = w * w; w /= w.x + w.y + w.z; float3 p = i.p;
    float rock = saturate(1. - soft * 2.); float snow = saturate(soft * 2. - 1.); float soil = saturate(1. - rock - snow);
    float3 a0 = tex2D(_Main, p.zy * .021).rgb * w.x + tex2D(_Main, p.xz * .021).rgb * w.y + tex2D(_Main, p.xy * .021).rgb * w.z;
    float d0 = dot(a0, float3(rock, soil, snow)); float3 t = float3(0., 0., 1.); float d1 = .5; float3 nn = n;
    if (L < 260.)
    {
        float3 a1 = tex2D(_Main, p.zy * .23).rgb * w.x + tex2D(_Main, p.xz * .23).rgb * w.y + tex2D(_Main, p.xy * .23).rgb * w.z; d1 = dot(a1, float3(rock, soil, snow));
        float4 bx = tex2D(_Nrm, p.zy * .23); float4 by = tex2D(_Nrm, p.xz * .23); float4 bz = tex2D(_Nrm, p.xy * .23);
        float2 qx = lerp(bx.xy, bx.zw, saturate(soft * 2.)) * 2. - 1.; float2 qy = lerp(by.xy, by.zw, saturate(soft * 2.)) * 2. - 1.; float2 qz = lerp(bz.xy, bz.zw, saturate(soft * 2.)) * 2. - 1.;
        float k = f1 * (rock * 1.1 + soil * .9 + snow * .8); nn += (float3(0., qx.y, qx.x) * w.x + float3(qy.x, 0., qy.y) * w.y + float3(qz.x, qz.y, 0.) * w.z) * k;
    }
    float4 m4 = tex2D(_Nrm, p.xz * .021); float2 m0 = lerp(m4.zw, m4.xy, rock) * 2. - 1.; nn += float3(m0.x, 0., m0.y) * (rock * .5 + .12 + snow * .42) * f2 * (1. - f1 * .3); m4 = tex2D(_Nrm, p.xz * .0047 + .3); nn += float3(m4.z - .5, 0., m4.w - .5) * snow * .8 * f2; n = normalize(nn);
    float3 c = base * (1. + (d0 - .5) * lerp(.62, .16, snow) * (.35 + .65 * f2)) * (1. + (d1 - .5) * lerp(1.15, .14, snow) * f1);
    KSurf s = KNew(c, lerp(.93, .58, snow)); s.ao = lerp(1., .72 + .56 * d1, (1. - snow) * f1); s.trans = snow * .12;
    float3 o = KLit(s, i, n);
    if (snow > .3 && L < 40.) { float g = KHash(floor(p.xz * 90.) + floor(p.y * 40.)); float q = frac(g * 57. + dot(normalize(v), float3(3.1, 5.7, 4.3)) * 2.); o += KSunColour(p.y) * i.sh * smoothstep(.992, 1., q) * step(.965, g) * snow * (1. - L / 40.) * 2.2; }
    return o;
}

// ---------------------------------------------------------------- vertex motion, shared by all stages
float3 KMove(float3 p, float3 n, float4 col, float2 uv, float3 cam)
{
#if KIND == 4                                  // leaves and grass
    float a = col.a * col.a; float t = KTIME; float g = .55 + .45 * sin(t * .7 + p.x * .05 + p.z * .035); float2 w = KSTATEB.xy; float q = sin(t * 2.3 + p.x * .9 + p.z * .7) * .5 + sin(t * 5.1 + p.x * 2.7 + p.y) * .18; p.xz += w * (a * (.05 + .10 * g + .06 * q) * KSWAY); p.y -= a * .02 * g * KSWAY;
#endif
#if KIND == 100                                // cloth
    float a = col.a; float t = KTIME; float q = p.x * 1.3 + p.z * 1.1; float3 s = float3(KSTATEB.x, 0., KSTATEB.y); p += (n * sin(t * 6.5 + q * 2. - a * 5.) * .16 + s * (.10 + .06 * sin(t * 1.3 + q))) * a; p.y += a * a * .05 * sin(t * 3.1 + q);
#endif
#if KIND == 7                                  // lights keep a minimum size in the eye
    float3 d = p - cam; float L = length(d); d /= L; float3 r = normalize(cross(float3(0., 1., 0.), d)); float3 u = cross(d, r); float k = max(1., L * .015 * col.a / max(abs(uv.x), .01)); p += (r * uv.x + u * uv.y) * k; p -= d * min(1.2 * k, L * .3);
#endif
#if KIND == 22                                 // falling snow: one box of flakes that wraps round the eye
    float high = smoothstep(.50, .95, KHigh(cam.y)) * KSTATE.w; float t = KTIME; float3 q = p + float3(KSTATEB.x, 0., KSTATEB.y) * t * (1.4 + 2.4 * high) + float3(sin(t * .7 + p.y) * .4, -t * (.75 + .5 * col.a), cos(t * .6 + p.x) * .4);
    q = frac((q - cam) / 28.) * 28. - 14.; float L = length(q); float3 d = q / max(L, .01); float3 r = normalize(cross(float3(0., 1., 0.), d)); float3 u = cross(d, r); p = cam + q; float open = step(col.a, high) * step(.95, KRooms(p).r); p += (r * uv.x + u * uv.y) * open * max(1., L * .13);
#endif
#if KIND == 23                                 // birds on wide circles
    float t = KTIME * .16 + col.a * 6.283; float R = 26. + 34. * frac(col.a * 7.); float3 o = float3(cos(t), 0., sin(t)); float3 f = float3(-o.z, 0., o.x); float b = sin(KTIME * 7.5 + col.a * 50.) * smoothstep(-.2, .5, sin(KTIME * .7 + col.a * 20.)); p += o * R + float3(0., 5. * sin(t * 1.7) + 9. * frac(col.a * 3.), 0.) + (o + float3(0., -.35, 0.)) * uv.x * .62 + f * uv.y * .55 + float3(0., .34 * abs(uv.x) * b, 0.);
#endif
    return p;
}

// ---------------------------------------------------------------- one function per kind; returns premultiplied nothing: rgb, alpha
float4 KSurface(KIn i)
{
    i.col.rgb = i.col.rgb * (i.col.rgb * (i.col.rgb * .305306 + .682171) + .012523);     // authored as sRGB
    float3 n = normalize(i.n); float3 v = normalize(i.cam - i.p); float3 c = float3(1., 0., 1.); float al = 1.;
#if KIND == 0 || KIND == 100
    float2 uv = i.uv * KTILE; float3 t = float3(1., 1., 1.); float L = length(i.cam - i.p);
  #ifdef KTEX
    t = tex2D(_Main, uv).rgb; float3 t2 = tex2D(_Main, uv * .137 + .31).rgb; t *= lerp(1., KLum(t2) / .5, .16);
   #ifdef KPLAIN
    t = lerp(float3(.8, .8, .8), t, .3);
   #endif
  #endif
  #ifdef KNRM
    n = KBump(i.p, n, uv, KUnpack(tex2D(_Nrm, uv).xy, KPAR.z));
  #endif
    KSurf s = KNew(t * i.col.rgb * KTINT, KPAR.x); s.metal = KPAR.y; s.trans = KPAR.w;
  #if KIND == 100
    float3 x = tex2D(_Main, i.uv * 3.).rgb; s.alb = i.col.rgb * KTINT * x;
  #endif
  #if defined(KTEX)
    s.rough = saturate(s.rough + (.5 - KLum(t)) * .12);
  #endif
    c = KLit(s, i, n);
#elif KIND == 1
    c = KGround(i, n, i.col.rgb, i.col.a, 1.);
#elif KIND == 2
    float2 m = KMacroUV(i.p); float3 b = tex2D(_KMacro, m).rgb; float3 q = tex2D(_KMacroN, m).rgb; float2 xz = q.xy * 2. - 1.; n = normalize(float3(xz.x, sqrt(max(1. - dot(xz, xz), .02)), xz.y)); float l = KLum(b); float soft = smoothstep(.38, .60, l) * .5 + .5 * saturate((max(b.r, b.g) - b.b) * 9. + smoothstep(.38, .60, l)); 
    c = KGround(i, n, b, saturate(soft), 0.);
#elif KIND == 3
    { float q = tex2D(_Main, i.p.xz * .0021).r; float3 b = i.col.rgb * (.55 + .9 * q); float3 w = float3(q - .5, 0., .5 - tex2D(_Main, i.p.zx * .0017).r); n = normalize(n + w * .9); c = b * (KSunColour(i.p.y) * saturate(dot(n, K_SUN)) * smoothstep(-3300., -2300., i.p.y + 900. * q) + KAmbient(n, i.p.y)); }
#elif KIND == 4
    float4 t = tex2D(_Main, i.uv); al = t.a; if (dot(n, v) < 0.) n = normalize(n - 1.2 * dot(n, v) * v); KSurf s = KNew(t.rgb * i.col.rgb, .85); s.trans = .55; s.ao = lerp(.62, 1., i.col.a); c = KLit(s, i, n);
#elif KIND == 5
    float3 t = tex2D(_Main, i.uv).rgb; al = i.col.a; KSurf s = KNew(t * i.col.rgb, KPAR.x); s.emi = t * KGLOW * .55; c = KLit(s, i, n);
#elif KIND == 6
    c = i.col.rgb * (KGLOW * (.72 + .28 * saturate(dot(n, v))));
#elif KIND == 7
    float g = saturate(1. - length(i.uv)); al = saturate(g * g * .9 + smoothstep(.62, .85, g)) * lerp(.4, 1., i.col.a) * lerp(.25, 1., saturate(length(i.cam - i.p) / 45.)); c = i.col.rgb * (.8 + 5. * smoothstep(.66, .95, g));
#elif KIND == 8
    float2 u = i.uv; float q = tex2D(_Main, float2(u.x * .35 + i.obj.x, u.y * .4 - KTIME * .42)).r; float q2 = tex2D(_Main, float2(u.x * .8 - i.obj.z, u.y * .7 - KTIME * .75)).r; float w = abs(u.x - .5 + (q - .5) * .5 * u.y) * 2.; float f = saturate((1. - w - u.y * .9 + (q2 - .5) * 1.1) * 2.2) * smoothstep(0., .08, u.y) * (1. - smoothstep(.6, 1., u.y)); c = lerp(float3(1.5, .28, .03), float3(2.6, 1.5, .5), f * f) * f;
#elif KIND == 9
    float r = length(i.uv - .5) * 2.; float g = saturate(1. - r); c = i.col.rgb * float3(.86, .93, 1.) * (g * g * g * .9 + smoothstep(.72, .86, g) * 2.4) * (.8 + .2 * sin(KTIME * 2. + i.p.x * 40.)); 
#elif KIND == 10
    float q = tex2D(_Main, i.uv * .4 + float2(KTIME * .008, 0.)).r; c = i.col.rgb * i.col.a * (.25 + .9 * q) * (.35 + .65 * abs(dot(n, v))) * .13;
#elif KIND == 11
    { float L = length(i.cam - i.p); float2 u = i.p.xz; float3 a = tex2D(_Nrm, u * .043 + KTIME * float2(.006, .009)).rgb; float3 b = tex2D(_Nrm, u * .19 - KTIME * float2(.017, .011)).rgb; float3 e = tex2D(_Nrm, u * .0091 + KTIME * float2(.0012, -.0015)).rgb;
      float k = 1. / (1. + L * .012); float2 q = (a.xy - .5) * .10 * (k + .12) + (b.xy - .5) * .11 * k + (e.xy - .5) * .05; n = normalize(float3(q.x, 1., q.y));
      float3 r = reflect(-v, n); r.y = abs(r.y) + .004; float3 o = i.p - float3(20., K_LAKE, -4980.); float R = 1500.; float bq = dot(o, r); float t = -bq + sqrt(max(bq * bq - dot(o, o) + R * R, 1.)); float3 d = normalize(o + r * t); float3 m = KMIRROR(d);
      float fr = .025 + .975 * KPow5(1. - saturate(dot(n, v))); float sun = tex2D(_KMacroN, KMacroUV(i.p)).b * i.sh; float3 h = normalize(v + K_SUN); float sp = pow(saturate(dot(n, h)), 700.) * 34. + pow(saturate(dot(n, h)), 90.) * .5;
      float3 deep = float3(.006, .042, .046) + float3(.012, .045, .036) * (1. - i.col.r); c = deep * (KAmbient(float3(0., 1., 0.), i.p.y) * 1.6 + KSunColour(i.p.y) * sun * .22) * (1. - fr) + m * fr + KSunColour(i.p.y) * sp * sun; al = saturate(max(.30 + .70 * smoothstep(0., .55, i.col.r), fr)) * smoothstep(0., .12, i.col.g + .02); }
#elif KIND == 12
    { float2 u = i.uv; float2 a = tex2D(_Nrm, u + float2(0., KTIME * .35)).xy - .5; float2 b = tex2D(_Nrm, u * 2.3 + float2(.3, KTIME * .8)).xy - .5; n = normalize(n + float3(a.x + b.x, 0., a.y + b.y) * .55); float fr = .03 + .97 * KPow5(1. - saturate(dot(n, v))); float3 r = reflect(-v, n); r.y = abs(r.y);
      float f = smoothstep(.10, .34, a.y + b.y + a.x) * .8; KSurf s = KNew(lerp(i.col.rgb * float3(.045, .13, .15), float3(.75, .82, .86), f), .2); c = KLit(s, i, n) * (1. - fr) + KSky(r, i.p.y) * fr * .8; al = saturate(i.col.a * (.62 + .38 * f + fr * .3)); }
#elif KIND == 13
    { float2 u = i.uv; float3 a = tex2D(_Main, u * float2(1., .5) + float2(0., KTIME * .55)).rgb; float3 b = tex2D(_Main, u * float2(1.9, .8) + float2(.37, KTIME * .85)).rgb; float q = saturate(a.r * .8 + b.g * .6 - .22); if (dot(n, v) < 0.) n = -n; float lit = tex2D(_KMacroN, KMacroUV(i.p)).b; 
      float3 l = KAmbient(float3(0., 1., 0.), i.p.y) * 1.15 + KSunColour(i.p.y) * lit * (.30 + .5 * pow(saturate(-dot(v, K_SUN)), 3.)); c = float3(.86, .94, .97) * l * (.62 + .5 * q); al = saturate(i.col.a * (q * 1.35 + .10)); }
#elif KIND == 14
    { float2 u = i.uv - .5; float r = length(u) * 2.; float a = tex2D(_Main, i.uv * .5 + i.obj.xz * .13 + float2(KTIME * .012, -KTIME * .03)).r; float b = tex2D(_Main, i.uv * .9 - i.obj.zx * .11 + float2(-KTIME * .02, -KTIME * .05)).r; al = saturate((1. - smoothstep(.15, 1., r)) * (a + b - .55) * 1.5) * i.col.a; float near = saturate(length(i.cam - i.p) * .25 - .1); al *= near; c = KAmbient(float3(0., 1., 0.), i.p.y) * 1.5 + KSunColour(i.p.y) * .22; }
#elif KIND == 24                                // dust and snow thrown up by the wheels: particles, already turned to the eye
    { float2 u = i.uv - .5; float r = length(u) * 2.; float a = tex2D(_Main, i.uv * .55 + i.col.rg * 3.1).r; al = saturate((1. - smoothstep(.05, 1., r)) * (a * 1.9 - .25)) * i.col.a * saturate(length(i.cam - i.p) * .17 - .22); c = i.col.rgb * (KAmbient(float3(0., 1., 0.), i.p.y) * 1.25 + KSunColour(i.p.y) * .30 * (.35 + .65 * i.sh)); }
#elif KIND == 15
    { float L = length(i.cam - i.p); float2 u = i.p.xz; float a = tex2D(_Main, u * .00023 + KTIME * float2(.00012, .00005)).r; float b = tex2D(_Main, u * .0011 - KTIME * float2(.0003, .0002)).r; float e = tex2D(_Main, u * .0061 + KTIME * .0007).r; float fd = exp(-L / 5000.); e = lerp(.5, e, exp(-L / 900.)); b = lerp(.5, b, fd); float q = a * .55 + b * .3 + e * .15; float up = step(0., v.y);
      float2 g = float2(tex2D(_Main, u * .0011 + float2(.012, 0.) - KTIME * float2(.0003, .0002)).r - b, tex2D(_Main, u * .0011 + float2(0., .012) - KTIME * float2(.0003, .0002)).r - b); n = normalize(n - float3(g.x, 0., g.y) * 2.2 * fd);
      float3 top = float3(.98, .97, .97) * (KSunColour(i.p.y) * (saturate(dot(n, K_SUN) * .9 + .06) * .62) + KAmbient(n, i.p.y) * (.75 + .5 * q)); float s = saturate(-dot(v, K_SUN)); float3 low = float3(.40, .46, .55) * (.75 + .5 * q) + float3(1., .6, .32) * .42 * s * s * s * (1.2 - q); c = lerp(low, top, up);
      al = i.col.a * i.col.a * lerp(.45, 1., i.col.a); al = saturate(al * 2.4 + (q - .52) * 2.4 * (1. - al)) * step(.004, al); al *= lerp(.80, .985, up) * saturate(L / 420. + abs(i.cam.y - i.p.y) / 90. - .12); }
#elif KIND == 16
    { float2 u = i.uv * KTILE; float3 t = tex2D(_Main, u).rgb; float3 vt = v - n * dot(v, n); float2 pr = float2(vt.x + vt.z, vt.y) * .16; float3 t2 = tex2D(_Main, u * .61 + pr + .4).rgb; float2 w3 = float2(dot(i.p.xz, float2(.7, .3)) * .05, i.p.y * .22); float3 st = tex2D(_Main, w3 + pr * .3).rgb; n = KBump(i.p, n, u, KUnpack(tex2D(_Nrm, u).xy, .55));
      float fr = .05 + .95 * KPow5(1. - saturate(dot(n, v))); float3 mk = tex2D(_Main, i.p.xz * .013 + i.p.y * .009).rgb; float th = saturate(.10 + .55 * t2.r + .16 * st.g + (mk.r - .5) * 1.1); float3 body = lerp(float3(.035, .16, .235), float3(.42, .66, .74), th * th); body = lerp(body, float3(.80, .90, .94), saturate(t2.b * .8 + t.b * .3) * .22); body = lerp(body * i.col.rgb, float3(.80, .86, .91), saturate(1. - i.col.a)); KSurf s = KNew(body * (.72 + .4 * t.r), .18); s.trans = .5; float4 rm = float4(1., 1., 1., 1.);
  #ifdef KLOCAL
      rm = KRooms(i.p);
  #endif
      s.emi = body * float3(.10, .20, .25) * (.35 + .65 * rm.g); c = KLit(s, i, n) + KReflect(reflect(-v, n), i.p.y) * fr * .35 * rm.rgb; }
#elif KIND == 17
    { float x = dot(i.p - i.obj, K_CORE_AX); float3 t = tex2D(_Main, i.uv * .7).rgb; float3 t2 = tex2D(_Main, i.uv * .43 + v.xy * .12).rgb; float d = x - (KSTATE.z - 4.) * .34; float g = exp(-d * d * 9.); n = KBump(i.p, n, i.uv, KUnpack(tex2D(_Nrm, i.uv).xy, .3)); float fr = .06 + .94 * KPow5(1. - saturate(dot(n, v)));
      c = float3(.20, .47, .56) * (.22 + .5 * t2.r) + float3(.70, .95, 1.) * g * (.55 + .9 * t.r + t2.b * 1.2) + KReflect(reflect(-v, n), i.p.y) * fr * .45; float3 h = normalize(v + normalize(float3(.2, 1., .1))); c += float3(1., 1., 1.) * pow(saturate(dot(n, h)), 160.) * .8; al = saturate(.30 + .28 * t.r + fr + g * .18); }
#elif KIND == 18
    { float q = tex2D(_Main, i.uv * .9).r; c = i.col.rgb * i.col.a * float3(.55, .90, 1.) * (.45 + .75 * q) * .75; }
#elif KIND == 19
    { float3 r = reflect(-v, n); float3 q = i.p.y < K_LAKE + 120. ? KMIRROR(r) : KReflect(r, i.p.y); float3 h = normalize(v + K_SUN); c = q * float3(.93, .95, .96) + KSunColour(i.p.y) * pow(saturate(dot(n, h)), 1400.) * 26. + float3(.01, .012, .014); }
#elif KIND == 20
    { float3 r = reflect(-v, n); float fr = .06 + .94 * KPow5(1. - saturate(abs(dot(n, v)))); c = (i.p.y < K_LAKE + 120. ? KMIRROR(r) : KReflect(r, i.p.y)) * fr + float3(.010, .013, .015); al = saturate(fr + .22); }
#elif KIND == 21
    { float3 d = -v; float y = i.cam.y; c = KSky(d, y); float s = saturate(dot(d, K_SUN)); float cov = 0.;
      if (d.y > .015) { float2 u = d.xz / (d.y + .10); float a = tex2D(_Main, u * float2(.030, .085) + KTIME * .00025).r; float b = tex2D(_Main, u * float2(.11, .21) + float2(KTIME * .0005, .3)).r; float e = tex2D(_Main, u * .013 + .17).r; float q = smoothstep(.50, .86, a * .62 + b * .30 + e * .22) * smoothstep(.015, .22, d.y); cov = q; c = lerp(c, float3(.92, .80, .72) * (.8 + .5 * s * s), q * lerp(.52, .22, KHigh(y))); }
      c += float3(1., .86, .62) * (smoothstep(.99986, .99995, s) * 30. * (1. - cov) + pow(s, 900.) * 1.3 + pow(s, 120.) * .25);
      float st = KHigh(y); if (st > .55 && d.y > .35) { float3 g = floor(d * 260.); float k = KHash(g.xy + g.z * 17.); c += float3(.7, .8, 1.) * step(.9988, k) * (st - .55) * .30 * (d.y - .35); }
      float4 fog = KCloudFog(i.cam, d, 9000.); c = lerp(c, fog.rgb, fog.a); }
#elif KIND == 22
    c = KAmbient(float3(0., 1., 0.), i.p.y) * 1.25 + KSunColour(i.p.y) * .22 * i.sh; al = saturate(1. - dot(i.uv, i.uv)) * .75 * saturate(1.35 - length(i.p - i.cam) / 13.) * saturate(length(i.p - i.cam) * 2. - .3);
#elif KIND == 23
    c = float3(.020, .022, .026) + KAmbient(n, i.p.y) * .03;
#endif
#if KIND != 21
    float4 air = KAir(i.cam, i.p);
  #if KIND == 7
    al *= lerp(air.a, 1., .6);
  #elif KIND == 8 || KIND == 9 || KIND == 10 || KIND == 18
    c *= air.a;
  #else
    c = c * air.a + air.rgb * (1. - air.a);
  #endif
#endif
    return float4(KTone(c), al);
}
#endif
