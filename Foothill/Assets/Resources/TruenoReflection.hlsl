#ifndef SANROKU_TRUENO_REFLECTION
#define SANROKU_TRUENO_REFLECTION
#include "Daylight.hlsl"
// Shared by the body clear coat and the laminated glass.
TEXTURECUBE(_StreetView);
SAMPLER(sampler_StreetView);
float _StreetViewReady;
float3 PaintedStreet(float3 ray, float blur)
{
    float horizon = .16 + .046*sin(ray.x*16+ray.z*5) + .015*sin(ray.z*55);
    float blue = smoothstep(horizon-.024,horizon+.024,ray.y);
    float3 fallback = lerp(float3(.038,.088,.091),SummerSky(ray.y),blue);
    float3 capture = SAMPLE_TEXTURECUBE_LOD(_StreetView,sampler_StreetView,ray,blur).rgb;
    float3 scene = lerp(fallback,capture,_StreetViewReady);
    float value = dot(scene,float3(.23,.65,.12));
    float wash = .17*smoothstep(.065,.1,value)+.22*smoothstep(.235,.276,value)
               + .28*smoothstep(.48,.535,value);
    float3 reflected=lerp(scene,scene*(wash+.035)/max(.075,value),.26+.53*CEL_WEIGHT-.18*RALLY_WEIGHT);
    return reflected;
}
#endif
