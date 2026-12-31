Shader "Sanroku/Auto Glass"
{
    Properties
    {
        _BaseColor("Tint",Color)=(.14,.21,.26,1)
        _Tint("Shade",Range(0,1))=.4
        _Heater("Rear screen",Float)=0
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Transparent" "Queue"="Transparent" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull Off
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma target 3.0
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "TruenoReflection.hlsl"
            CBUFFER_START(UnityPerMaterial)
                float4 _BaseColor;
                float _Tint;
                float _Heater;
            CBUFFER_END
            float _InsideTrueno;
            struct Pane {float4 pos:SV_POSITION; float3 world:TEXCOORD0; float3 normal:TEXCOORD1; float t:TEXCOORD2;};
            Pane Vert(float3 position:POSITION,float3 normal:NORMAL,float2 uv:TEXCOORD0)
            {
                Pane o;
                o.world=TransformObjectToWorld(position);
                o.pos=TransformWorldToHClip(o.world);
                o.normal=TransformObjectToWorldNormal(normal);
                o.t=uv.y;
                return o;
            }
            half4 Frag(Pane i):SV_Target
            {
                float3 n=normalize(i.normal);
                float3 v=GetWorldSpaceNormalizeViewDir(i.world);
                float grazing=pow(1-saturate(abs(dot(n,v))),2);
                float3 r=reflect(-v,n);
                float3 block=PaintedStreet(r,.89-.24*RALLY_WEIGHT);
                float sky=smoothstep(.04,.36,r.y);
                float open=smoothstep(.134,.58,dot(block,float3(.21,.67,.12)));
                float neutral=dot(block,float3(.23,.64,.13));
                float3 outside=lerp(neutral*float3(.835,.984,1.135),block,.44-.19*sky);
                // The laminated windshield catches the sky at grazing angles.
                // Keep the view from the driver's side almost completely clear.
                float sweep=dot(r,float3(.44,.91,-.31));
                float flash=(smoothstep(.305,.324,sweep)-smoothstep(.411,.423,sweep))
                           +.64*(smoothstep(.444,.451,sweep)-smoothstep(.464,.471,sweep));
                float3 c=lerp(_BaseColor.rgb*float3(.48,.66,.81),outside,.27+.132*sky+.188*grazing);
                c+=flash*(.42+.58*open)*float3(.063,.098,.109)*(.92+.44*CEL_WEIGHT);
                float alpha=lerp(saturate(_Tint+.043+.18*grazing+.057*open*sky),.023,_InsideTrueno);
                if (_Heater>.5)
                {
                    // Filter the eleven thin heater wires below pixel size.
                    float row=(i.t-.163)/.068;
                    float w=max(.013,fwidth(row));
                    float dist=abs(frac(row+.5)-.5);
                    float wire=saturate((.017+w*.5-dist)/w)*saturate(.08/w)
                               *step(abs(row-5),5.4);
                    c=lerp(c,float3(.05,.036,.026),wire);
                    alpha=lerp(alpha,.91,wire);
                }
                return half4(c,alpha);
            }
            ENDHLSL
        }
    }
}
