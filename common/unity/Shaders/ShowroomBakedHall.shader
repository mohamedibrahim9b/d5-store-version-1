// Light for the hall is baked in Blender and stored in _LightMap (second UV set).
// The shader only reads it and adds one reflection sample: no live lights, no shadows, cheap on phones.
// The floor can take a live mirror picture instead (_ShowroomMirror*, set by a script such as TourFloorMirror).
Shader "Showroom/Baked Hall"
{
    Properties
    {
        [MainTexture] _BaseMap ("Albedo", 2D) = "white" {}
        [MainColor] _BaseColor ("Colour", Color) = (1,1,1,1)
        [Normal] _BumpMap ("Normal map", 2D) = "bump" {}
        _BumpScale ("Normal strength", Float) = 0
        _Metallic ("Metallic", Range(0,1)) = 0
        _Roughness ("Roughness", Range(0.02,1)) = 0.5
        _Reflectance ("Reflectance (non-metal)", Range(0,0.2)) = 0.04
        [HDR] _EmissionColor ("Emission", Color) = (0,0,0,1)
        [NoScaleOffset] _LightMap ("Baked light (Blender)", 2D) = "white" {}
        [NoScaleOffset] _ReflectionCube ("Reflection (Blender)", Cube) = "black" {}
        _ReflectionMips ("Reflection blur levels", Float) = 6
        _LocalLight ("Metal follows the baked light", Range(0,2)) = 0
        _AverageLight ("Baked light around the reflection centre", Float) = 0.75
        _Mirror ("Floor: may use the live mirror", Float) = 0
        _Polish ("Brushed look, from the alpha of the albedo", Range(0,2)) = 0
        _ProbePosition ("Reflection centre", Vector) = (0,2,0,0)
        _RoomMin ("Room box min", Vector) = (-6.3,0,-6.3,0)
        _RoomMax ("Room box max", Vector) = (6.3,4.5,6.3,0)
        _RoundRoom ("Round room: radius, ceiling height", Vector) = (0,3.75,0,0)
        _LowCeiling ("Opening half width X, half length Z, height of the ceiling around it", Vector) = (0,0,0,0)
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull", Float) = 2
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Cull [_Cull]

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "ShowroomPicture.hlsl"

        TEXTURE2D(_BaseMap);        SAMPLER(sampler_BaseMap);
        TEXTURE2D(_BumpMap);        SAMPLER(sampler_BumpMap);
        TEXTURE2D(_LightMap);       SAMPLER(sampler_LightMap);
        TEXTURECUBE(_ReflectionCube); SAMPLER(sampler_ReflectionCube);

        CBUFFER_START(UnityPerMaterial)
            float4 _BaseMap_ST;
            half4 _BaseColor;
            half4 _EmissionColor;
            float4 _ProbePosition;
            float4 _RoomMin;
            float4 _RoomMax;
            float4 _RoundRoom;
            float4 _LowCeiling;
            half4 _ReflectionCube_HDR;
            half _BumpScale;
            half _Metallic;
            half _Roughness;
            half _Reflectance;
            half _ReflectionMips;
            half _LocalLight;
            half _AverageLight;
            half _Mirror;
            half _Polish;
            half _Cull;
        CBUFFER_END

        // The same for the whole scene. Strength stays 0 when no mirror script runs.
        TEXTURE2D(_ShowroomMirrorPicture); SAMPLER(sampler_ShowroomMirrorPicture);
        float4 _ShowroomMirror;             // strength, floor height, blur (picture pixels per unit of spread), light that is written as 1

        struct Attributes
        {
            float4 positionOS : POSITION;
            float3 normalOS : NORMAL;
            float4 tangentOS : TANGENT;
            float2 uv : TEXCOORD0;
            float2 lightUV : TEXCOORD1;
            UNITY_VERTEX_INPUT_INSTANCE_ID
        };

        struct Varyings
        {
            float4 positionCS : SV_POSITION;
            float4 uv : TEXCOORD0;          // xy = material, zw = baked light
            float3 positionWS : TEXCOORD1;
            half3 normalWS : TEXCOORD2;
            half4 tangentWS : TEXCOORD3;
            float4 screen : TEXCOORD4;
            UNITY_VERTEX_OUTPUT_STEREO
        };

        Varyings Vert(Attributes v)
        {
            Varyings o = (Varyings)0;
            UNITY_SETUP_INSTANCE_ID(v);
            UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
            o.positionWS = TransformObjectToWorld(v.positionOS.xyz);
            o.positionCS = TransformWorldToHClip(o.positionWS);
            float4 half_ = o.positionCS * 0.5;
            o.screen = float4(half_.x + half_.w, half_.y * _ProjectionParams.x + half_.w, o.positionCS.zw);
            o.uv = float4(v.uv * _BaseMap_ST.xy + _BaseMap_ST.zw, v.lightUV);
            o.normalWS = (half3)TransformObjectToWorldNormal(v.normalOS);
            o.tangentWS = half4((half3)TransformObjectToWorldDir(v.tangentOS.xyz), v.tangentOS.w * GetOddNegativeScale());
            return o;
        }
        ENDHLSL

        Pass
        {
            Name "Forward"
            Tags { "LightMode"="UniversalForward" }

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma target 3.0
            #pragma multi_compile_instancing

            float4 _ShowroomMirrorPicture_TexelSize;

            // Four soft looks around the place: the picture is smaller than the screen, and one look shows its steps as beads
            half3 LiveMirror(float2 at, float level)
            {
                float2 a = _ShowroomMirrorPicture_TexelSize.xy * exp2(level) * float2(0.75, 0.25), b = _ShowroomMirrorPicture_TexelSize.xy * exp2(level) * float2(-0.25, 0.75);
                return (SAMPLE_TEXTURE2D_LOD(_ShowroomMirrorPicture, sampler_ShowroomMirrorPicture, at + a, level).rgb
                      + SAMPLE_TEXTURE2D_LOD(_ShowroomMirrorPicture, sampler_ShowroomMirrorPicture, at - a, level).rgb
                      + SAMPLE_TEXTURE2D_LOD(_ShowroomMirrorPicture, sampler_ShowroomMirrorPicture, at + b, level).rgb
                      + SAMPLE_TEXTURE2D_LOD(_ShowroomMirrorPicture, sampler_ShowroomMirrorPicture, at - b, level).rgb) * (0.25 * _ShowroomMirror.w);
            }

            // Where the reflected ray meets the room, so the picture lines up with the real walls.
            float3 RoomDirection(float3 positionWS, float3 r)
            {
                float3 safe = float3(abs(r.x) < 1e-4 ? 1e-4 : r.x, abs(r.y) < 1e-4 ? 1e-4 : r.y, abs(r.z) < 1e-4 ? 1e-4 : r.z);
                float t;
                if (_RoundRoom.x > 0)
                {
                    float2 p = positionWS.xz - _ProbePosition.xz;
                    float a = max(dot(r.xz, r.xz), 1e-6), b = dot(p, r.xz), c = dot(p, p) - _RoundRoom.x * _RoundRoom.x;
                    t = (sqrt(max(b * b - a * c, 0)) - b) / a;
                    if (r.y > 1e-4) t = min(t, (_RoundRoom.y - positionWS.y + _RoomMin.y) / r.y);
                }
                else
                {
                    float3 hit = max((_RoomMax.xyz - positionWS) / safe, (_RoomMin.xyz - positionWS) / safe);
                    t = min(min(hit.x, hit.y), hit.z);
                }
                // A lower ceiling around the raised middle: a ray that misses the opening stops there.
                if (_LowCeiling.z > positionWS.y && r.y > 1e-4)
                {
                    float s = (_LowCeiling.z - positionWS.y) / r.y;
                    float2 past = abs(positionWS.xz + r.xz * s) - _LowCeiling.xy;
                    t = lerp(t, min(t, s), smoothstep(-0.8, 0.8, max(past.x, past.y)));             // soft, a hard edge would show in brushed metal
                }
                return positionWS + r * t - _ProbePosition.xyz;
            }

            half4 Frag(Varyings i, bool front : SV_IsFrontFace) : SV_Target
            {
                half4 surface = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv.xy);
                half3 albedo = surface.rgb * _BaseColor.rgb;
                half polish = (surface.a - 0.5) * _Polish;          // better polished patches reflect more
                half3 baked = SAMPLE_TEXTURE2D(_LightMap, sampler_LightMap, i.uv.zw).rgb;

                half3 n = normalize(i.normalWS);
                if (_BumpScale > 0)
                {
                    half3 b = UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, i.uv.xy), _BumpScale);
                    half3 side = cross(n, i.tangentWS.xyz) * i.tangentWS.w;
                    n = normalize(i.tangentWS.xyz * b.x + side * b.y + n * b.z);
                }
                n = front ? n : -n;

                half3 v = (half3)normalize(_WorldSpaceCameraPos - i.positionWS);
                half nv = saturate(dot(n, v));
                float3 dir = RoomDirection(i.positionWS, reflect(-v, n));
                half mip = _Roughness * (1.7 - 0.7 * _Roughness) * _ReflectionMips;
                half4 env = SAMPLE_TEXTURECUBE_LOD(_ReflectionCube, sampler_ReflectionCube, dir, mip);
                half envAlpha = max(_ReflectionCube_HDR.w * (env.a - 1.0) + 1.0, 0.0);
                half3 reflection = env.rgb * (_ReflectionCube_HDR.x * PositivePow(envAlpha, _ReflectionCube_HDR.y));

                // The cube is a picture from the middle of the hall: metal scales it by the light that really reaches this spot.
                if (_LocalLight > 0)
                    reflection *= pow(clamp(dot(baked, half3(0.3, 0.6, 0.1)) / _AverageLight, 0.15, 3.0), _LocalLight);

                if (_Mirror * _ShowroomMirror.x > 0 && abs(i.positionWS.y - _ShowroomMirror.y) < 0.03 && n.y > 0.9)
                {
                    // the longer the way from the floor to the mirrored thing, the softer it is
                    float way = distance(dir + _ProbePosition.xyz, i.positionWS), near = distance(_WorldSpaceCameraPos, i.positionWS);
                    float rough = _Roughness * _Roughness + 0.09 * _Metallic;             // brushed metal spreads it further
                    float pixels = _ShowroomMirror.z * rough * way / (way + near);
                    half3 live = LiveMirror(i.screen.xy / i.screen.w, log2(max(pixels, 1)));
                    // thin gold lines keep most of their own shine: under a dark wall they would turn black
                    reflection = lerp(reflection, live, _ShowroomMirror.x * (1 - 0.65 * _Metallic));
                }

                reflection *= max(1 + polish, 0);

                half keep = 0.96 * (1 - _Metallic);
                half3 f0 = lerp(_Reflectance.xxx, albedo, _Metallic);
                half grazing = saturate(2 - _Roughness - keep);
                // Seen along its surface everything mirrors like glass. On worked gold that turned every edge that is seen from the
                // side into a white thread of one pixel, and those crawl: metal keeps its own colour.
                half fresnel = Pow4(1 - nv) * (1 - nv) * (1 - _Metallic);
                half r2 = _Roughness * _Roughness;
                half3 mirrored = lerp(f0, grazing.xxx, fresnel);
                half3 specular = mirrored * reflection / (r2 * r2 + 1);

                // light that is mirrored away no longer reaches the colour below
                return half4(ShowroomPicture(albedo * baked * keep * (1 - mirrored) + specular + _EmissionColor.rgb), 1);
            }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            ColorMask R
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment FragDepth
            #pragma multi_compile_instancing
            half FragDepth(Varyings i) : SV_Target { return i.positionCS.z; }
            ENDHLSL
        }

        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode"="DepthNormals" }
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment FragNormals
            #pragma multi_compile_instancing
            half4 FragNormals(Varyings i, bool front : SV_IsFrontFace) : SV_Target
            {
                half3 n = normalize(i.normalWS);
                return half4(front ? n : -n, 0);
            }
            ENDHLSL
        }
    }
}
