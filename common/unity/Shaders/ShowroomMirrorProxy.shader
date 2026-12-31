// The light copy of a hall that only the floor mirror draws (built by ShowroomMirrorProxy.cs).
// Vertex colour = average colour of the material, times the baked light. Alpha 1 = already lit (lamps, light strips, plants).
Shader "Showroom/Mirror Proxy"
{
    Properties
    {
        [NoScaleOffset] _LightMap ("Baked light (Blender)", 2D) = "white" {}
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Cull Back
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            TEXTURE2D(_LightMap); SAMPLER(sampler_LightMap);
            float4 _ShowroomMirror;             // w = light that is written as 1
            struct Attributes { float4 positionOS : POSITION; float4 colour : COLOR; float2 lightUV : TEXCOORD0; };
            struct Varyings { float4 positionCS : SV_POSITION; half4 colour : COLOR; float2 lightUV : TEXCOORD0; };

            Varyings Vert(Attributes v)
            {
                Varyings o;
                o.positionCS = TransformObjectToHClip(v.positionOS.xyz);
                o.colour = v.colour;
                o.lightUV = v.lightUV;
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                half3 baked = SAMPLE_TEXTURE2D(_LightMap, sampler_LightMap, i.lightUV).rgb;
                return half4(i.colour.rgb * lerp(baked, 1, i.colour.a) / max(_ShowroomMirror.w, 1), 1);
            }
            ENDHLSL
        }
    }
}
