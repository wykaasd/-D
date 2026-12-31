Shader "Sanroku/Summer"
{
    Properties
    {
        _BaseMap("Paint", 2D) = "white" {}
        _BaseColor("Pigment", Color) = (1,1,1,1)
        _Painted("Painted light", Range(0,1)) = 0
        _Wash("Paint wash", Color) = (1,1,1,0)
        _Backdrop("Distant ridge", Float) = 0
        _Foliage("Painted foliage", Float) = 0
        _Paving("Paved surface", Float) = 0
        _Pane("Glazing", Float) = 0
        _Portrait("Character", Float) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" }
        Cull Off
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
        TEXTURE2D(_BaseMap);
        SAMPLER(sampler_BaseMap);
        CBUFFER_START(UnityPerMaterial)
            float4 _BaseColor, _Wash;
            float _Painted, _Backdrop, _Foliage, _Paving, _Pane, _Portrait;
        CBUFFER_END
        ENDHLSL
        Pass
        {
            Tags { "LightMode" = "UniversalForward" }
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma target 3.0
            #include "Resources/CabinLight.hlsl"
            #include "Resources/Daylight.hlsl"
            float4 _SanrokuCar, _SanrokuFeet, _TruenoBeam;
            float _InsideTrueno, _CabSeated;
            float4x4 _DriverHeadFrame;
            float scatter(float2 p)
            {
                float3 q = frac(p.xyx * float3(.1031,.103,.0973));
                q += dot(q, q.yzx+33.33);
                return frac((q.x+q.y)*q.z);
            }
            float washNoise(float2 p)
            {
                float2 i = floor(p), f = frac(p);
                f = f*f*(3-2*f);
                return lerp(lerp(scatter(i), scatter(i+float2(1,0)), f.x),
                            lerp(scatter(i+float2(0,1)),scatter(i+1),f.x),f.y);
            }
            struct Surface
            {
                float4 screen : SV_POSITION;
                float3 worldPosition : TEXCOORD0;
                float3 normal : TEXCOORD1;
                float2 uv : TEXCOORD2;
                half4 parts : TEXCOORD3;
                float4 portrait : TEXCOORD4;
            };
            Surface Vert(float4 position : POSITION, float3 normal : NORMAL, float2 uv : TEXCOORD0,
                         half4 color : COLOR, float4 portrait : TEXCOORD2)
            {
                Surface output;
                output.worldPosition = TransformObjectToWorld(position.xyz);
                // Continue the blue above the painted ridge when looking up.
                // Keep the low mountains fixed in world space.
                if (_Backdrop>.5 && uv.y>.99) output.worldPosition.y=214;
                output.normal = TransformObjectToWorldNormal(normal);
                output.screen = TransformWorldToHClip(output.worldPosition);
                output.uv = uv;
                if (_Backdrop>.5) output.uv.y=(output.worldPosition.y+38)/117+.028;
                output.parts = color;
                output.portrait=portrait;
                return output;
            }
            half4 Frag(Surface input) : SV_Target
            {
                if (_Portrait>.5 && _InsideTrueno>.5) clip(input.parts.a-.5);
                float2 uv=input.uv;
                if (_Backdrop>.5) uv.y=clamp(uv.y,.003,.997);
                half4 pigment = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, uv) * _BaseColor;
                clip(pigment.a - .45);
                float3 p = input.worldPosition;
                if (_Backdrop>.5) return half4(MountainLight(pigment.rgb,p.y/134),1);
                if (_Paving<.5 && _Foliage<.5)
                    pigment.rgb=lerp(pigment.rgb,_Wash.rgb,_Wash.a*.31);
                half3 n = normalize(input.normal);
                Light sun = GetMainLight(TransformWorldToShadowCoord(p));
                half cosine = dot(n, sun.direction);
                half band = .43 * smoothstep(.015,.13,cosine) + .47 * smoothstep(.34,.46,cosine)
                          + .1 * smoothstep(.68,.79,cosine);
                float sunlit=lerp(sun.shadowAttenuation,smoothstep(.25,.72,sun.shadowAttenuation),CEL_WEIGHT);
                band=lerp(band,saturate(cosine*1.11+.075),.20+.72*RALLY_WEIGHT);
                half3 shade=OpenShade(n.y)+float3(.90,.789,.58)*band*sunlit;
                if (_Foliage > .5)
                {
                    // Keep the painted highlights on the canopy, even on crossed planes.
                    float angle = abs(dot(n,GetWorldSpaceNormalizeViewDir(p)));
                    clip(angle-.31);
                    return half4(CanopyLight(pigment.rgb,sunlit,p.y),1);
                }
                if (_Portrait > .5)
                {
                    half key = smoothstep(-.11,.025,cosine) * sun.shadowAttenuation;
                    float4 rest=input.portrait;
                    float3 v=GetWorldSpaceNormalizeViewDir(p);
                    float edge=pow(1-saturate(dot(n,v)),3);
                    float3 outdoor=pigment.rgb*lerp(float3(.624,.538,.619),float3(1.115,1.083,1.076),key);
                    if (rest.w>.5 && rest.w<1.5)
                    {
                        // A single drawn cheek plane replaces the fragmented
                        // geometric shadow around the eye sockets and nose.
                        float3 sunHead=mul((float3x3)_DriverHeadFrame,sun.direction);
                        float cheek=rest.x*12.9;
                        float side=cheek*sunHead.x;
                        float underBrow=smoothstep(1.626,1.658,rest.y-.009*abs(cheek));
                        float bridge=saturate(1-abs(rest.x)*62)*saturate(1-abs(rest.y-1.606)*38);
                        float plane=smoothstep(1.548,1.605,rest.y)-smoothstep(1.608,1.626,rest.y);
                        float mask=sunHead.z+.42*sunHead.y+.81*side+.217*bridge+.143*plane
                            -.125*saturate(1-abs(rest.y-1.623+.005*abs(cheek))*85)-.58*underBrow;
                        float fill=smoothstep(-.045,.029,mask)*(.88+.12*sunlit);
                        fill=lerp(key,fill,smoothstep(.008,.052,rest.z));
                        float3 skin=lerp(float3(.751,.633,.726),float3(1.136,1.12,1.115),fill);
                        // Keep the catchlights bright behind the bangs.
                        float eyes=saturate(1-abs(rest.y-1.621)*55)*smoothstep(.069,.083,rest.z);
                        skin=lerp(skin,1,eyes*smoothstep(.30,.74,pigment.b));
                        float blush=saturate(1-abs(rest.y-1.605)*57)*smoothstep(.27,.46,abs(cheek));
                        outdoor=pigment.rgb*skin*lerp(1,float3(1.06,.944,.96),blush);
                    }
                    else if (rest.w>1.5 && rest.w<2.5)
                    {
                        float crown=rest.y+.155*abs(rest.x)+.004*sin(rest.x*85+rest.z*68);
                        float lock=saturate(.52+dot(n,normalize(v+sun.direction))*.56);
                        float sheen=(smoothstep(1.702,1.707,crown)-smoothstep(1.718,1.72,crown))*lock;
                        outdoor=pigment.rgb*lerp(float3(.44,.506,.807),float3(1.17,1.05,1.12),key);
                        outdoor+=float3(.097,.081,.09)*(sheen*.44+edge)*saturate(.39+.72*cosine);
                    }
                    else if (rest.w>2.5)
                    {
                        float fold=.53*smoothstep(-.23,-.16,cosine)+.47*smoothstep(.36,.405,cosine);
                        float3 cloth=lerp(float3(.425,.501,.724),float3(1.23,1.21,1.24),fold*sunlit);
                        outdoor=pigment.rgb*cloth+float3(.032,.059,.099)*edge*saturate(cosine+.6);
                    }
                    if (_CabSeated>0 || _InsideTrueno>.5)
                    {
                        float3 eye=GetWorldSpaceNormalizeViewDir(p);
                        if (input.parts.r>.5)
                            return half4(lerp(outdoor,DrivingSkin(p,n,eye,pigment.rgb,input.parts.b,key),
                                max(_InsideTrueno,_CabSeated)),1);
                        if (_InsideTrueno<.5 && input.parts.g<.5) return half4(outdoor,1);
                        float3 normal=CabDirection(n);
                        float3 ray=reflect(-CabDirection(eye),normal);
                        float lift=smoothstep(-.56,.9,normal.y);
                        float3 lit=pigment.rgb*(.38+.29*lift+.17*key);
                        float glint=smoothstep(.37,.88,ray.y)+.68*smoothstep(.46,.51,ray.y)*(1-smoothstep(.57,.61,ray.y));
                        lit+=input.parts.g*float3(.036,.046,.061)*glint;
                        return half4(lerp(outdoor,lit,max(_InsideTrueno,_CabSeated)),1);
                    }
                    return half4(outdoor,1);
                }
                float2 uvWorld = p.xz + p.yy * float2(.67,1.29);
                float broad = washNoise(uvWorld * .66);
                float fine = washNoise(uvWorld * 8.5);
                if (_Paving > .5)
                {
                    // Retain fine aggregate on the apron, with wider cool
                    // blue-grey planes of asphalt on the road.
                    float value=dot(pigment.rgb,float3(.24,.65,.11));
                    float apron=saturate(_Wash.a*3);
                    float level=lerp(value*.855,.364+.40*(value-.34),apron);
                    pigment.rgb=level*lerp(float3(.76,.883,1.08),float3(1,.992,.969),apron);
                    float mottling = .62*broad+.28*fine+.10*washNoise(uvWorld*46.3);
                    float stain = 1-smoothstep(.18,.34,mottling);
                    pigment.rgb *= .92+.17*mottling-.09*stain;
                    // Fine aggregate, patch repairs, and faded wheel paths along the lane.
                    float approach = max(0,p.z-9);
                    float x = p.x - 3.25*(cos(approach*.125)-1);
                    float lane = abs(abs(x-8.46)-1.76);
                    float track = 1-smoothstep(.08,.33,abs(lane-.71)+.1*broad);
                    pigment.rgb *= 1-.085*track*(.48+.52*fine);
                    float2 corner = p.xz - float2(-3.2,5);
                    float toShop = dot(corner,float2(.80162,-.59783));
                    float side = abs(dot(corner,float2(.59783,.80162)));
                    pigment.rgb *= 1-.29*(1-smoothstep(1.46,1.98,toShop))*(1-smoothstep(5.79,6.4,side));
                }
                else
                {
                    half baseDirt = 1-smoothstep(.02,.8,p.y);
                    float streak = washNoise(uvWorld*float2(16,.95)+p.zz*2);
                    pigment.rgb *= .953+.067*broad+.043*fine-baseDirt*(.09+.11*streak);
                    // Neutralise the old ochre wash on the concrete slabs.
                    if (n.y>.78 && p.y<.29)
                    {
                        float value=dot(pigment.rgb,float3(.24,.65,.11));
                        float neutral=1-smoothstep(.19,.27,abs(pigment.r-pigment.b));
                        pigment.rgb=lerp(pigment.rgb,value*float3(.975,1,1.025),.69*neutral);
                    }
                }
                half3 color = pigment.rgb * lerp(shade, half3(1,1,1),_Painted);
                if (n.y>.73 && (_Paving>.5 || p.y<.23))
                {
                    float2 toCar = p.xz - _SanrokuCar.xy;
                    float2 local = abs(float2(dot(toCar,float2(_SanrokuCar.w,-_SanrokuCar.z)),
                                              dot(toCar,_SanrokuCar.zw)));
                    float2 delta = max(0,local-float2(.48,1.38));
                    float body = 1-smoothstep(.04,.75,length(delta));
                    float tyres = 1-smoothstep(.05,.32,length(local-float2(.69,1.2)));
                    float contact = max(.57*body,.83*tyres)*saturate(dot(_SanrokuCar.zw,_SanrokuCar.zw));
                    float feet = (1-smoothstep(.05,.43,distance(p.xz,_SanrokuFeet.xy)))*_SanrokuFeet.z;
                    color *= 1-max(contact,.43*feet);
                    if (_TruenoBeam.y>0)
                    {
                        float along = dot(toCar,_SanrokuCar.zw)-1.94;
                        float lateral = abs(local.x-.58);
                        float beam = (1-smoothstep(.24,.95,lateral/max(.12,.24+.22*along)))
                                   * smoothstep(.3,2.25,along)*(1-smoothstep(6,17,along));
                        float height = abs(p.y-_TruenoBeam.x+.124);
                        color += _TruenoBeam.y * beam * (1-smoothstep(.4,2.5,height))*half3(.185,.153,.086);
                    }
                }
                if (_Pane > 0)
                {
                    float3 ray = reflect(-GetWorldSpaceNormalizeViewDir(p),n);
                    float skyline = .053 + washNoise(ray.xz*9)*.15;
                    half sky = smoothstep(skyline-.012,skyline+.012,ray.y);
                    float3 reflected=lerp(float3(.022,.098,.131),SummerSky(ray.y)*.81,sky);
                    // Painted curtain folds and oblique glints on distant
                    // windows. Leave the shop's shelving and labels visible.
                    float streetPane=step(.34,_Pane);
                    float across=p.x*n.z-p.z*n.x;
                    float folds=washNoise(float2(across*6,2.1*floor(p.y*.36)));
                    float curtain=smoothstep(.26,.49,folds)*(.54+.46*cos(across*23));
                    float flash=frac(across*.265-p.y*.183+.113*ray.x);
                    float sliver=smoothstep(.28,.302,flash)-smoothstep(.39,.411,flash);
                    float glint=sliver+.3*(smoothstep(.422,.438,flash)-smoothstep(.45,.468,flash));
                    float3 room=color*lerp(.91,.49,streetPane)+streetPane*curtain*float3(.094,.096,.097);
                    color=lerp(room,reflected,_Pane*.79)+glint*float3(.034,.051,.068)*(.34+.66*streetPane);
                }
                return half4(color,1);
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode"="ShadowCaster" }
            ZWrite On ColorMask 0
            HLSLPROGRAM
            #pragma vertex ShadowVert
            #pragma fragment ShadowFrag
            float3 _LightDirection;
            struct IslandShadowVaryings { float4 clipPos : SV_POSITION; float2 uv : TEXCOORD0; };
            IslandShadowVaryings ShadowVert(float4 vertex : POSITION, float3 normal : NORMAL, float2 uv : TEXCOORD0)
            {
                IslandShadowVaryings o;
                float3 p = TransformObjectToWorld(vertex.xyz);
                o.clipPos = TransformWorldToHClip(ApplyShadowBias(p, TransformObjectToWorldNormal(normal), _LightDirection));
                #if UNITY_REVERSED_Z
                    o.clipPos.z = min(o.clipPos.z,UNITY_NEAR_CLIP_VALUE);
                #else
                    o.clipPos.z = max(o.clipPos.z,UNITY_NEAR_CLIP_VALUE);
                #endif
                o.uv = uv;
                return o;
            }
            half4 ShadowFrag(IslandShadowVaryings i) : SV_Target
            {
                if (_Foliage>.5) clip(SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,i.uv).a-.55);
                return 0;
            }
            ENDHLSL
        }
    }
}
