// Clear glass for balustrades and shelves: a light tint plus one reflection sample, no refraction, cheap on phones.
Shader "Showroom/Glass"
{
    Properties
    {
        [MainColor] _BaseColor ("Tint, alpha = how visible", Color) = (0.91,0.90,0.85,0.10)
        [NoScaleOffset] _ReflectionCube ("Reflection (Blender)", Cube) = "black" {}
        _Reflectance ("Reflectance", Range(0,0.2)) = 0.04
        _ProbePosition ("Reflection centre", Vector) = (0,2,0,0)
        _RoomMin ("Room box min", Vector) = (-6.3,0,-6.3,0)
        _RoomMax ("Room box max", Vector) = (6.3,4.5,6.3,0)
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Transparent" "Queue"="Transparent" }

        Pass
        {
            Name "Forward"
            Tags { "LightMode"="UniversalForward" }
            Blend One OneMinusSrcAlpha
            ZWrite Off
            Cull Back

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma target 3.0
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "ShowroomPicture.hlsl"

            TEXTURECUBE(_ReflectionCube); SAMPLER(sampler_ReflectionCube);

            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor;
                float4 _ProbePosition;
                float4 _RoomMin;
                float4 _RoomMax;
                half4 _ReflectionCube_HDR;
                half _Reflectance;
            CBUFFER_END

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD1;
                half3 normalWS : TEXCOORD2;
                UNITY_VERTEX_OUTPUT_STEREO
            };

            Varyings Vert(Attributes v)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.positionWS = TransformObjectToWorld(v.positionOS.xyz);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.normalWS = (half3)TransformObjectToWorldNormal(v.normalOS);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                half3 n = normalize(i.normalWS);
                half3 v = (half3)normalize(_WorldSpaceCameraPos - i.positionWS);
                half nv = saturate(dot(n, v));
                float3 r = reflect(-v, n);
                float3 safe = float3(abs(r.x) < 1e-4 ? 1e-4 : r.x, abs(r.y) < 1e-4 ? 1e-4 : r.y, abs(r.z) < 1e-4 ? 1e-4 : r.z);
                float3 hit = max((_RoomMax.xyz - i.positionWS) / safe, (_RoomMin.xyz - i.positionWS) / safe);
                float3 dir = i.positionWS + r * min(min(hit.x, hit.y), hit.z) - _ProbePosition.xyz;
                half4 env = SAMPLE_TEXTURECUBE_LOD(_ReflectionCube, sampler_ReflectionCube, dir, 0.5);
                half envAlpha = max(_ReflectionCube_HDR.w * (env.a - 1.0) + 1.0, 0.0);
                half3 reflection = env.rgb * (_ReflectionCube_HDR.x * PositivePow(envAlpha, _ReflectionCube_HDR.y));

                half fresnel = _Reflectance + (1 - _Reflectance) * Pow4(1 - nv) * (1 - nv);
                half alpha = _BaseColor.a;
                half cover = saturate(alpha + fresnel);
                return half4(ShowroomPicture((_BaseColor.rgb * alpha + reflection * fresnel) / max(cover, 1e-3)) * cover, cover);
            }
            ENDHLSL
        }
    }
}
