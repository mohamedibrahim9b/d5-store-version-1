// Pictures of the signs with solid letters, for a visitor who is too far away to see that they are solid (ShowroomFarSigns.cs).
// A letter of 4 cm is about a pixel wide from 10 m, and solid letters then break up and crawl with every step. A picture has
// softer and softer copies for the distance, so it stands still. Close by it fades out and the real letters are seen.
Shader "Showroom/Far Sign"
{
    Properties
    {
        [NoScaleOffset] _Pictures ("Every sign from the front, from its left and from its right", 2DArray) = "" {}
        _Near ("Real letters: metres on one pixel of the screen", Float) = 0.0040
        _Far ("Picture only: metres on one pixel of the screen", Float) = 0.0055
        _Side ("Tangent of the angle of the side pictures", Float) = 1.73
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Transparent" "Queue"="Transparent-10" }
        Pass
        {
            Name "Forward"
            Tags { "LightMode"="UniversalForward" }
            Blend One OneMinusSrcAlpha, One OneMinusSrcAlpha        // the pictures hold colour times coverage
            ZWrite Off
            Cull Back
            Offset -1, -1

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma target 3.5
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            TEXTURE2D_ARRAY(_Pictures); SAMPLER(sampler_Pictures);
            CBUFFER_START(UnityPerMaterial)
                float _Near, _Far, _Side;
            CBUFFER_END

            // uv.xy = place in the picture, uv.z = number of the first of its three pictures; size = metres of the picture
            struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; float4 tangentOS : TANGENT; float3 uv : TEXCOORD0; float2 size : TEXCOORD1; };
            struct Varyings { float4 positionCS : SV_POSITION; float3 uv : TEXCOORD0; float3 place : TEXCOORD1; };

            Varyings Vert(Attributes v)
            {
                Varyings o;
                float3 at = TransformObjectToWorld(v.positionOS.xyz), eye = _WorldSpaceCameraPos - at;
                o.positionCS = TransformWorldToHClip(at);
                o.uv = v.uv;
                // how far to the side the visitor stands: -1 = where the left picture was taken, 0 = in front, 1 = right
                o.place = float3(v.uv.xy * v.size, dot(eye, v.tangentOS.xyz) / max(dot(eye, v.normalOS), 0.05) / _Side);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float2 across = ddx(i.place.xy), up = ddy(i.place.xy);
                half away = smoothstep(_Near, _Far, sqrt(max(dot(across, across), dot(up, up))));
                clip(away - 0.004);
                half side = saturate(abs(i.place.z));
                half4 front = SAMPLE_TEXTURE2D_ARRAY(_Pictures, sampler_Pictures, i.uv.xy, i.uv.z);
                half4 beside = SAMPLE_TEXTURE2D_ARRAY(_Pictures, sampler_Pictures, i.uv.xy, i.uv.z + (i.place.z < 0 ? 1 : 2));
                return lerp(front, beside, side) * away;             // finished colours: ShowroomPicture was in the pictures already
            }
            ENDHLSL
        }
    }
}
