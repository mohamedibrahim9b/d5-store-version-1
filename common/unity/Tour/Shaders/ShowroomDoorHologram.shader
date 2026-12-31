// Small quiet hologram that marks a door the visitor can press: smoked glass, hairline rings, one slow arc. No texture.
Shader "Showroom/Door Hologram"
{
    Properties
    {
        [HDR] _Color ("Main light", Color) = (1.55, 1.22, 0.78, 1)
        [HDR] _Accent ("Moving light", Color) = (0.75, 1.45, 1.60, 1)
        _Glass ("Smoked glass", Color) = (0.045, 0.040, 0.045, 0.62)
        [Enum(Hologram,0,Solid,1)] _Mode ("Shape", Float) = 0
        _Press ("Pressed", Range(0,1)) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Transparent" "Queue"="Transparent" }
        Pass
        {
            Name "Forward"
            Tags { "LightMode"="UniversalForward" }
            Blend One OneMinusSrcAlpha          // colours below are already multiplied by their opacity
            ZWrite Off
            Cull Back

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "../../ShowroomCommon/Shaders/ShowroomPicture.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _Color, _Accent, _Glass;
                half _Mode, _Press;
            CBUFFER_END

            struct Attributes { float4 positionOS : POSITION; float2 uv : TEXCOORD0; };
            struct Varyings { float4 positionCS : SV_POSITION; float2 uv : TEXCOORD0; };

            Varyings Vert(Attributes v)
            {
                Varyings o;
                o.positionCS = TransformObjectToHClip(v.positionOS.xyz);
                o.uv = v.uv;
                return o;
            }

            // hairline that never gets thinner than a pixel, so it does not flicker far away
            half Hair(float d, float wide)
            {
                float px = max(fwidth(d), 1e-5);
                float w = max(wide, px * .6);
                return saturate((w - abs(d)) / px + .5) * saturate(wide / w + .35);
            }

            float Segment(float2 p, float2 a, float2 b)
            {
                float2 q = p - a, e = b - a;
                return length(q - e * saturate(dot(q, e) / dot(e, e)));
            }

            // 1 at the head of an arc, fading along its tail
            half Arc(float angle, float speed, float span)
            {
                float t = frac(angle / TWO_PI - _Time.y * speed);
                return saturate(1. - (1. - t) / span);
            }

            half4 Finished(half4 c) { return half4(ShowroomPicture(c.rgb / max(c.a, 1e-3)) * c.a, c.a); }

            half4 Frag(Varyings i) : SV_Target
            {
                float2 p = i.uv * 2. - 1.;
                half breath = .5 + .5 * sin(_Time.y * 1.6);
                if (_Mode < .5)
                {
                    float r = length(p), angle = atan2(p.y, p.x);
                    float px = max(fwidth(r), 1e-5);
                    half inside = saturate((.74 - r) / px + .5);
                    half a = inside * _Glass.a;
                    half3 c = _Glass.rgb * a;
                    half line_ = Hair(r - .74, .009) * .85;                                   // rim of the glass
                    line_ += Hair(r - .64, .004) * .35;
                    half ticks = step(.80, frac(angle / TWO_PI * 48.)) * Hair(r - .845, .018) * .30;
                    float open = lerp(.92, 1.25, _Press);
                    half moving = Hair(r - .845, .010) * Arc(angle, .10, .22);                // one slow arc outside
                    moving += Hair(r - .64, .008) * Arc(-angle, .07, .16) * .8;               // and one inside, the other way
                    float2 q = float2(abs(p.x), p.y);                                         // arrow: go in
                    half arrow = Hair(Segment(q, float2(0., .36), float2(.13, .23)), .016);
                    arrow = max(arrow, Hair(Segment(q, float2(0., .23), float2(.13, .10)), .016) * (.35 + .4 * breath));
                    half soft = exp(-pow((r - .74) / .09, 2.)) * (.10 + .08 * breath + .5 * _Press);
                    half pressed = inside * _Press * .55 + Hair(r - open * .8, .012) * _Press * (1. - _Press) * 3.;
                    half main = saturate(line_ + ticks + arrow + pressed);
                    c = c * (1. - main) + _Color.rgb * (main + soft * .8);
                    c += _Accent.rgb * moving;
                    half gone = 1. - smoothstep(.35, .85, _Press);                             // dissolves while the door opens
                    return Finished(half4(c, saturate(a + main * (1. - a) + moving * .6 + soft * .35))) * gone;
                }
                return Finished(half4(_Color.rgb * 1.3, 1.));
            }
            ENDHLSL
        }
    }
}
