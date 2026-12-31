// Exposure, colour filter and tone curve of the finished picture, read from one small table while the hall is drawn.
// The usual way (post-processing) draws the whole screen again and again in every frame, which is most of the work of a phone,
// and smooths the edges before the bright parts are brought down, so gold lines and light strips crawl.
// Off until a script such as TourPicture hands the table over. The camera must then have post-processing and HDR off.
#ifndef SHOWROOM_PICTURE_INCLUDED
#define SHOWROOM_PICTURE_INCLUDED

#include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Color.hlsl"

TEXTURE3D(_ShowroomTable); SAMPLER(sampler_ShowroomTable);
float4 _ShowroomTableSize;                  // cells along one side, 0 = no table

half3 ShowroomPicture(half3 light)
{
    if (_ShowroomTableSize.x > 0)
    {
        float3 at = saturate(LinearToLogC(max(light, 0)));
        light = SAMPLE_TEXTURE3D_LOD(_ShowroomTable, sampler_ShowroomTable, (at * (_ShowroomTableSize.x - 1) + 0.5) / _ShowroomTableSize.x, 0).rgb;
    }
    return light;
}
#endif
