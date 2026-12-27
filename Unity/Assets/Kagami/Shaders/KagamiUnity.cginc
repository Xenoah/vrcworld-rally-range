// The frame that Unity needs around KagamiCore.cginc: textures, matrices, shadows and stereo.
#ifndef KAGAMI_UNITY
#define KAGAMI_UNITY
#include "UnityCG.cginc"
#include "AutoLight.cginc"

sampler2D _Main, _Nrm, _KMacro, _KMacroN; samplerCUBE _Cube;
float4 _Tint, _Par; float _Tile, _Glow, _Cut;
// written by KagamiAir. Udon may only set globals that begin with _Udon.
float _Udon_KTime, _Udon_KFar; float4 _Udon_KState, _Udon_KWind;
#define KRUNS (_Udon_KFar > .01)                    // false in the editor before Play
#define KTIME (KRUNS ? _Udon_KTime : _Time.y)
#define KSTATE (KRUNS ? _Udon_KState : float4(0., 0., 0., .5))
#define KSTATEB (KRUNS ? _Udon_KWind : float4(.75, .25, 0., 0.))
#define KFAR (KRUNS ? _Udon_KFar : 1.)
#define KSWAY 1.
#define KTINT _Tint.rgb
#define KPAR _Par
#define KTILE _Tile
#define KGLOW _Glow
#define KCUBE(d) texCUBE(_Cube, d).rgb
#include "KagamiCore.cginc"

struct KIn0 { float4 vertex : POSITION; float3 normal : NORMAL; float2 uv : TEXCOORD0; float4 col : COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };

#ifndef KSHADOW
struct KVar
{
    float4 pos : SV_POSITION; float3 wp : TEXCOORD0; float3 n : TEXCOORD1; float2 uv : TEXCOORD2; float4 col : TEXCOORD3; nointerpolation float3 o : TEXCOORD4;
    UNITY_SHADOW_COORDS(5)
    UNITY_VERTEX_OUTPUT_STEREO
};
struct KShift { float4 vertex; };
KVar KVert(KIn0 v)
{
    KVar o; UNITY_SETUP_INSTANCE_ID(v); UNITY_INITIALIZE_OUTPUT(KVar, o); UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
    float3 cam = _WorldSpaceCameraPos;
#ifdef KSKYDOME
    o.pos = UnityObjectToClipPos(v.vertex); o.wp = v.vertex.xyz; o.n = v.normal; o.col = 1.;
#else
    // relative to the eye: without this, near things tremble 5 km from the origin
    o.o = float3(unity_ObjectToWorld._m03, unity_ObjectToWorld._m13, unity_ObjectToWorld._m23);
    float3 rel = mul((float3x3)unity_ObjectToWorld, v.vertex.xyz) + (o.o - cam); float3 w = rel + cam; float2 uv = v.uv;
    float3 n = normalize(mul(v.normal, (float3x3)unity_WorldToObject) + float3(0., 1.e-9, 0.));
    o.wp = KMove(w, n, v.col, uv, cam); rel += o.wp - w; o.n = n; o.col = v.col;
  #if KIND == 7 || KIND == 22
    uv = sign(uv);
  #endif
    o.uv = uv; o.pos = mul(UNITY_MATRIX_P, float4(mul((float3x3)UNITY_MATRIX_V, rel), 1.));
    v.vertex = mul(unity_WorldToObject, float4(o.wp, 1.));
    UNITY_TRANSFER_SHADOW(o, float2(0., 0.));
#endif
    return o;
}
float4 KFrag(KVar v, bool face : SV_IsFrontFace) : SV_Target
{
    UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(v);
    KIn i; i.cam = _WorldSpaceCameraPos; i.p = v.wp; i.n = v.n; i.uv = v.uv; i.col = v.col; i.obj = v.o; i.sh = 1.;
#ifdef KSKYDOME
    i.p = i.cam + normalize(v.wp) * 20000.;
#else
    UNITY_LIGHT_ATTENUATION(atten, v, v.wp); i.sh = atten;
#endif
#ifdef KTWO
    if (!face) i.n = -i.n;
#endif
    float4 c = KSurface(i);
#ifdef KCUT
    c.a = saturate((c.a - KCUT) / max(fwidth(c.a), .0001) + .5); clip(c.a - .2);      // the rest of the edge is alpha to coverage
#endif
#ifdef KADD
    c.a = 0.;
#endif
#ifdef KBLEND
    c.rgb *= c.a;
#endif
    return c;
}
#else
struct KVarS { V2F_SHADOW_CASTER; float2 uv : TEXCOORD1; UNITY_VERTEX_OUTPUT_STEREO };
KVarS KVertShadow(KIn0 v)
{
    KVarS o; UNITY_SETUP_INSTANCE_ID(v); UNITY_INITIALIZE_OUTPUT(KVarS, o); UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
    float3 w = mul(unity_ObjectToWorld, float4(v.vertex.xyz, 1.)).xyz; float3 n = UnityObjectToWorldNormal(v.normal);
    v.vertex = mul(unity_WorldToObject, float4(KMove(w, n, v.col, v.uv, _WorldSpaceCameraPos), 1.));
    TRANSFER_SHADOW_CASTER_NORMALOFFSET(o); o.uv = v.uv; return o;
}
float4 KFragShadow(KVarS i) : SV_Target
{
  #ifdef KCUT
    clip(tex2D(_Main, i.uv).a - KCUT);
  #endif
    SHADOW_CASTER_FRAGMENT(i)
}
#endif
#endif
