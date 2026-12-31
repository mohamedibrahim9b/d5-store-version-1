// Shows the finished picture and smooths it only ALONG its edges (TourCalmLines.cs), so gold lines stop crawling and stay sharp.
// The edge filter of Unity looks at one slope around a pixel. A line of one pixel has two that cancel out, so it smears thin
// lines and letters in any direction. Here four slopes are compared, which gives the true direction of a line too.
Shader "Hidden/Showroom/Calm Lines"
{
    Properties { [NoScaleOffset] _Picture ("Picture", 2D) = "black" {} }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            ZTest Always
            ZWrite Off
            Cull Off
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            TEXTURE2D(_Picture); SAMPLER(sampler_Picture);
            float4 _Picture_TexelSize;
            struct Attributes { float4 positionOS : POSITION; };
            struct Varyings { float4 positionCS : SV_POSITION; float2 uv : TEXCOORD0; };

            Varyings Vert(Attributes v)                     // a square from -0.5 to 0.5 that fills the screen
            {
                Varyings o;
                o.positionCS = float4(v.positionOS.x * 2, v.positionOS.y * 2 * _ProjectionParams.x, UNITY_NEAR_CLIP_VALUE, 1);
                o.uv = v.positionOS.xy + 0.5;
                return o;
            }

            half3 Colour(float2 uv) { return SAMPLE_TEXTURE2D_LOD(_Picture, sampler_Picture, uv, 0).rgb; }
            float Light(half3 c) { return sqrt(dot(c, half3(0.299, 0.587, 0.114))); }              // as the eye sees it
            float At(float2 uv, float x, float y) { return Light(Colour(uv + _Picture_TexelSize.xy * float2(x, y))); }

            half4 Frag(Varyings i) : SV_Target
            {
                half3 c = Colour(i.uv);
                float e = Light(c), a = At(i.uv, -1, -1), b = At(i.uv, 0, -1), d = At(i.uv, 1, -1), f = At(i.uv, -1, 0),
                      g = At(i.uv, 1, 0), h = At(i.uv, -1, 1), j = At(i.uv, 0, 1), k = At(i.uv, 1, 1);
                // the slope in each corner: lighter to the right, lighter upwards
                float4 x = float4(b + e - a - f, d + g - b - e, e + j - f - h, g + k - e - j);
                float4 y = float4(f + e - a - b, e + g - b - d, h + j - f - e, j + k - e - g);
                float xx = dot(x, x), yy = dot(y, y), xy = dot(x, y), all = xx + yy;
                float strong = saturate((sqrt(all) * 0.25 - 0.02) / 0.02);
                if (strong <= 0) return half4(c, 1);        // most of the picture

                float turn = 0.5 * atan2(2 * xy, xx - yy);
                float2 along = float2(-sin(turn), cos(turn)) * _Picture_TexelSize.xy;
                float sure = sqrt((xx - yy) * (xx - yy) + 4 * xy * xy) / all;                      // 1 = a straight edge, 0 = a corner or a dot
                half3 calm = c * 0.25 + 0.25 * (Colour(i.uv + along) + Colour(i.uv - along))
                                      + 0.125 * (Colour(i.uv + 2 * along) + Colour(i.uv - 2 * along));
                return half4(lerp(c, calm, strong * sure), 1);
            }
            ENDHLSL
        }
    }
}
