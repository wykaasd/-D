Shader "Sanroku/Afternoon Ink"
{
    Properties
    {
        _Line ("Pencil strength", Range(0,1)) = .68
        _Air ("Distance haze", Range(0,1)) = .46
        _Warmth ("Afternoon light", Range(0,1)) = .52
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            Name "Afternoon"
            Cull Off ZWrite Off ZTest Always
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Paint
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.core/Runtime/Utilities/Blit.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            #include "Resources/Daylight.hlsl"
            float _Line, _Air, _Warmth;
            float _InsideTrueno;
            float distanceAt(float2 uv)
            {
                return LinearEyeDepth(SampleSceneDepth(uv), _ZBufferParams);
            }
            // Opposed taps cancel constant slopes. Only short steps towards
            // the eye can darken a joint, so a hand never outlines the street.
            float joint(float2 uv,float2 ray,float z)
            {
                float2 drop=z-float2(distanceAt(uv+ray),distanceAt(uv-ray));
                float concave=saturate((drop.x+drop.y-.0006)*135);
                return concave*(1-smoothstep(.038,.127,max(drop.x,drop.y)));
            }
            half4 Paint(Varyings i) : SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                float2 uv = i.texcoord;
                float2 pixel = rcp(_ScaledScreenParams.xy);
                float2 dx = float2(pixel.x,0), dy = float2(0,pixel.y);
                float z = distanceAt(uv);
                float4 adjacent = float4(distanceAt(uv+dx), distanceAt(uv-dx),
                                         distanceAt(uv+dy), distanceAt(uv-dy));
                float4 diff = adjacent - z;
                // Reject smooth changes in depth on oblique faces, notably the road.
                float2 crease = abs(diff.xz+diff.yw) / max(.25,z);
                float boundary = smoothstep(.005,.036,max(crease.x,crease.y));
                float nearest = min(min(adjacent.x,adjacent.y),min(adjacent.z,adjacent.w));
                float ink = boundary * lerp(.41,1,step(z,nearest+.001))
                          * (1-smoothstep(9,41,min(nearest,z)));
                half3 c = SAMPLE_TEXTURE2D_X(_BlitTexture,sampler_LinearClamp,uv).rgb;
                if (_InsideTrueno>.5 && z<1.55)
                {
                    float2 stepUV=pixel*(_ScaledScreenParams.y/900)*clamp(.72/z,.76,1.68);
                    float contact=joint(uv,stepUV*float2(2,1),z)+joint(uv,stepUV*float2(-1,2),z)
                        +joint(uv,stepUV*float2(4,-3),z)+joint(uv,stepUV*float2(3,4),z)
                        +joint(uv,stepUV*float2(9,1),z)+joint(uv,stepUV*float2(-1,9),z);
                    c*=1-.082*contact*(1-smoothstep(1.1,1.55,z));
                    ink*=.69;
                }
                // Grade the key light and ambient separately. Deep cockpit
                // values stay legible through the side windows and mirrors.
                float cabin=_InsideTrueno*(1-smoothstep(1.2,2.1,z));
                float luma=dot(c,float3(.226,.69,.084));
                float sat=1.065+.103*CEL_WEIGHT-.109*RALLY_WEIGHT;
                c=max(0,lerp(luma.xxx,c,lerp(sat,1,cabin)));
                c*=lerp(float3(.976,1.008,1.069),float3(1.02,1.005,.971),smoothstep(.035,.53,luma));
                c+=float3(.002,.003,.007)*(1-smoothstep(.085,.39,luma));
                float3 high=max(0,c-.805);
                c=min(c,.805)+high/(1+3.32*high);
                float3 lineColor=DayColor(float3(.010,.016,.041),float3(.016,.011,.039),float3(.012,.016,.025));
                c=lerp(c,lineColor,_Line*ink*(.91+.39*CEL_WEIGHT-.43*RALLY_WEIGHT));
                // Cool distance falloff ends at the painted panorama. Only
                // the sun-facing highlights carry a warm halation.
                float haze=smoothstep(10,79,z)*(1-smoothstep(80,112,z));
                c=lerp(c,DayColor(float3(.324,.606,.91),float3(.33,.48,.82),float3(.384,.547,.691)),
                    _Air*haze*(.68+.10*CEL_WEIGHT));
                float glow=smoothstep(.57,1.28,luma)*_Warmth*(1-cabin);
                c+=glow*float3(.086,.052,.019);
                float2 radial=uv-.5;
                c*=1-(.071+.224*RALLY_WEIGHT)*dot(radial,radial);
                float tooth = frac(52.982*frac(dot(i.positionCS.xy,float2(.06711,.005837))));
                return half4(c+(tooth-.5)*(.006+.01*CEL_WEIGHT)*sqrt(max(.01,luma)),1);
            }
            ENDHLSL
        }
    }
}
