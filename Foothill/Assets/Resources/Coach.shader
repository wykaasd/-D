Shader "Sanroku/Coach"
{
    Properties
    {
        _BaseColor("Paint", Color) = (1,1,1,1)
        _Gloss("Clear coat", Float) = 0
        _Glow("Reflector", Float) = 0
        _Pearl("Bodywork",Float) = 0
        _Upholstery("Interior",Float) = 0
        _CabFinish("Interior finish",Vector) = (0,0,0,0)
        _Mirror("Rear view",Float) = 0
        _Tread("Tyre tread",Float) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" }
        Cull Off
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "TruenoReflection.hlsl"
            #include "CabinLight.hlsl"
            CBUFFER_START(UnityPerMaterial)
                float4 _BaseColor;
                float4 _CabFinish;
                float _Gloss;
                float _Glow;
                float _Pearl;
                float _Upholstery;
                float _Mirror;
                float _Tread;
            CBUFFER_END
            TEXTURE2D(_TruenoRear);
            SAMPLER(sampler_TruenoRear);
            float _InsideTrueno;
            struct Surface
            {
                float4 clipPos : SV_POSITION;
                float3 worldPos : TEXCOORD0;
                float3 worldNormal : TEXCOORD1;
                float2 uv : TEXCOORD2;
                half cavity : TEXCOORD3;
            };
            Surface Vert(float4 vertex : POSITION, float3 normal : NORMAL, float2 uv : TEXCOORD0, half4 color : COLOR)
            {
                Surface output;
                output.worldPos = TransformObjectToWorld(vertex.xyz);
                output.clipPos = TransformWorldToHClip(output.worldPos);
                output.worldNormal = TransformObjectToWorldNormal(normal);
                output.uv=uv;
                output.cavity=color.r;
                return output;
            }
            half4 Frag(Surface input, FRONT_FACE_TYPE face : FRONT_FACE_SEMANTIC) : SV_Target
            {
                if (_Mirror>.5 && _InsideTrueno>.5)
                {
                    float3 view=SAMPLE_TEXTURE2D(_TruenoRear,sampler_TruenoRear,input.uv).rgb;
                    float shine=smoothstep(.43,.75,input.uv.y-.12*input.uv.x);
                    return half4(view*float3(.77,.85,.91)+float3(.014,.018,.021)+shine*float3(.029,.037,.046),1);
                }
                float3 normal = normalize(input.worldNormal) * IS_FRONT_VFACE(face, 1, -1);
                Light sun = GetMainLight(TransformWorldToShadowCoord(input.worldPos));
                float3 viewDir = GetWorldSpaceNormalizeViewDir(input.worldPos);
                if (_Upholstery>.5 && _Mirror<.5)
                    return half4(CabinPaint(input.worldPos,normal,viewDir,_BaseColor.rgb,
                        _CabFinish,_Glow,input.cavity,sun),1);
                float ndl = dot(normal, sun.direction);
                float band = .35 * smoothstep(.012,.105,ndl) + .25 * smoothstep(.45,.56,ndl)
                           + .13 * smoothstep(.71,.81,ndl);
                float3 reflected = reflect(-viewDir, normal);
                float3 ambient=OpenShade(normal.y);
                float3 tint=ambient+band*sun.shadowAttenuation*float3(1.015,.903,.727);
                float rim = pow(1-saturate(dot(viewDir,normal)),4);
                float3 color = _BaseColor.rgb*(tint+_Glow+_Upholstery*.22);
                if (_Tread>.5)
                {
                    // Sun-faded shoulders and two gently polished contact
                    // strips. Measure from the rolling hub in metres.
                    float3 fromHub=input.worldPos-TransformObjectToWorld(float3(0,0,0));
                    float across=abs(dot(fromHub,TransformObjectToWorldDir(float3(1,0,0))));
                    float radius=sqrt(max(0,dot(fromHub,fromHub)-across*across));
                    float wear=smoothstep(.289,.301,radius)
                              *(1-.56*smoothstep(.007,.017,abs(across-.032)));
                    color+=float3(.015,.013,.011)*wear*(.58+band*sun.shadowAttenuation);
                }
                if (_Gloss>.09)
                {
                    float3 env=PaintedStreet(reflected,lerp(2.32,.65,_Gloss)-.32*RALLY_WEIGHT);
                    float highlight = smoothstep(.965,.986,dot(reflected,sun.direction));
                    float horizon = smoothstep(.06,.09,reflected.y);
                    float sweep = horizon-smoothstep(.37,.404,reflected.y);
                    float3 coat=env*.38+float3(.73,.85,1)*(.107*rim+.082*sweep);
                    if (_Pearl>.5)
                    {
                        // Reserve headroom on sunlit enamel. The sky and
                        // reflected shop trim must still read over white.
                        float shoulder=smoothstep(.08,.31,normal.y);
                        float lift=saturate(.49+.51*normal.y);
                        float exposure=saturate(.39*lift+.61*band*sun.shadowAttenuation);
                        float3 shade=lerp(float3(.201,.288,.445),float3(.432,.585,.81),lift);
                        float3 sunPaint=lerp(float3(.746,.799,.879),float3(1.14,1.088,1.08),shoulder);
                        float3 enamel=lerp(shade,sunPaint,saturate(band*1.45)*sun.shadowAttenuation);
                        float3 bounce=env*(.73+.23*shoulder)+float3(.129,.184,.255);
                        float clear=.27+.117*rim-.106*CEL_WEIGHT+.144*RALLY_WEIGHT;
                        color=_BaseColor.rgb*lerp(enamel,bounce,clear);
                        // A folded highlight at the beltline follows the
                        // viewport reflection, including when the car rolls.
                        float glint=smoothstep(.183,.207,reflected.y)-smoothstep(.23,.257,reflected.y);
                        color+=float3(.84,.935,1)*(.058*sweep+.14*glint+.18*rim)*(.5+.72*exposure);
                        color+=highlight*sun.shadowAttenuation*float3(.49,.41,.32);
                    }
                    else color+=_Gloss*(coat+highlight*sun.shadowAttenuation*.33);
                }
                return half4(color,1);
            }
            ENDHLSL
        }
        UsePass "Universal Render Pipeline/Lit/ShadowCaster"
    }
}
