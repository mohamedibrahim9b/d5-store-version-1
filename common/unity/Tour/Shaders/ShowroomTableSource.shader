// Only for ShowroomPictureTable.cs: a strip with every brightness and colour that the table has to answer.
Shader "Hidden/Showroom/Table Source"
{
    Properties { _Cells ("Cells", Float) = 32 }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Cull Off
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Color.hlsl"
            CBUFFER_START(UnityPerMaterial)
                float _Cells;
            CBUFFER_END
            struct Varyings { float4 positionCS : SV_POSITION; float2 uv : TEXCOORD0; };
            Varyings Vert(float4 p : POSITION, float2 uv : TEXCOORD0)
            {
                Varyings o;
                o.positionCS = TransformObjectToHClip(p.xyz);
                o.uv = uv;
                return o;
            }
            float4 Frag(Varyings i) : SV_Target
            {
                float2 cell = floor(i.uv * float2(_Cells * _Cells, _Cells));
                float3 at = float3(fmod(cell.x, _Cells), cell.y, floor(cell.x / _Cells)) / (_Cells - 1);
                return float4(max(LogCToLinear(at), 0), 1);
            }
            ENDHLSL
        }
    }
}
