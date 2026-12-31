#ifndef SANROKU_DAYLIGHT_INCLUDED
#define SANROKU_DAYLIGHT_INCLUDED

// Zero is the default summer film palette. The alternate palettes change
// the light, ink and materials together, including in reflection cameras.
float2 _DaylightLook;
#define CEL_WEIGHT   (_DaylightLook.x)
#define RALLY_WEIGHT (_DaylightLook.y)
float3 DayColor(float3 film,float3 cel,float3 rally)
{
    return film+(cel-film)*CEL_WEIGHT+(rally-film)*RALLY_WEIGHT;
}

float3 SummerSky(float height)
{
    float t=saturate((height-.065)*2.18);
    float3 horizon=DayColor(float3(.48,.864,1.06),float3(.355,.78,1),float3(.63,.8,.93));
    float3 high=DayColor(float3(.019,.265,.85),float3(.04,.19,.665),float3(.078,.278,.57));
    return lerp(horizon,high,1-pow(1-t,2.15));
}

// Shadow faces see blue skylight from above and a little reflected light
// from the road below. The direct sunlight retains the midday warmth.
float3 OpenShade(float up)
{
    float3 fill=DayColor(float3(.235,.341,.543),float3(.251,.285,.545),float3(.255,.326,.417));
    return fill*(.84+.21*up)+float3(.06,.038,.031)*saturate(-up);
}

float3 MountainLight(float3 swatch,float height)
{
    // Separate the painted sky from the overlapping silhouettes. Keep the
    // original scalloped cloud edges and paint lighter faces over cool bases.
    float light=dot(swatch,float3(.23,.65,.12));
    float sky=smoothstep(.363,.47,light)*smoothstep(.405,.55,swatch.b);
    sky=max(sky,smoothstep(.252,.295,height));
    float cloud=smoothstep(-.224,.034,swatch.r-swatch.b)*smoothstep(.358,.568,light);
    float front=smoothstep(.554,.725,light);
    front=lerp(front,smoothstep(.607,.65,light),CEL_WEIGHT*.78);
    float3 cloudColor=lerp(float3(.553,.715,.963),float3(1.283,1.228,1.134),front);
    float3 blue=SummerSky(height);
    blue*=1+clamp((light-.474)*.14,-.032,.032);
    float3 air=lerp(blue,cloudColor,cloud*(1-smoothstep(.47,.565,height)));
    float distanceTone=saturate((swatch.b-swatch.g)*5.1+.16);
    float3 hill=swatch*float3(.62,1.06,1.27)+float3(.006,.022,.052);
    hill=lerp(hill,blue,.06+.29*distanceTone);
    return lerp(hill,air,sky);
}

float3 CanopyLight(float3 ink,float sun,float height)
{
    float lum=dot(ink,float3(.22,.7,.08));
    // Preserve bark and negative space between painted leaves.
    float leaf=smoothstep(.005,.063,ink.g-ink.b);
    float3 deep=DayColor(float3(.014,.066,.092),float3(.026,.052,.118),float3(.019,.055,.055));
    float3 mid=DayColor(float3(.069,.284,.149),float3(.078,.295,.17),float3(.094,.248,.129));
    float3 lime=DayColor(float3(.482,.741,.193),float3(.47,.736,.177),float3(.467,.662,.163));
    float t=smoothstep(.065,.58,lum);
    float steps=.31*smoothstep(.105,.134,lum)+.37*smoothstep(.228,.26,lum)+.32*smoothstep(.435,.49,lum);
    t=lerp(t,steps,.16+.72*CEL_WEIGHT);
    float3 green=lerp(deep,mid,saturate(2.48*t));
    green=lerp(green,lime,saturate((t-.38)*1.62));
    green+=saturate((lum-.56)*3)*float3(.381,.24,.169);
    green*=.83+.17*smoothstep(.35,5.25,height);
    green=lerp(green,ink*float3(.745,1.06,1.21),.211-.095*CEL_WEIGHT);
    float3 base=lerp(ink*float3(.72,.83,.99),green,leaf);
    return base*lerp(float3(.42,.62,.86),float3(1.08,1.05,.955),sun);
}
#endif
