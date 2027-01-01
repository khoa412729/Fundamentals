shader_type canvas_item;
uniform vec4 zenith : source_color;
uniform vec4 horizon : source_color;
uniform float pan;

void fragment(){
    // Two wind speeds and a stepped horizon. Leave quiet air around targets.
    vec2 p = floor(UV * vec2(480.,270.)) / 270.;
    vec3 dusk = mix(zenith.rgb, vec3(.79,.32,.42), smoothstep(.02,.65,p.y));
    dusk = mix(dusk, horizon.rgb, smoothstep(.31,.74,p.y));
    vec2 star = p - vec2(1.19 - pan * .00011,.43);
    float r = length(star);
    dusk += vec3(.59,.33,.17) * exp(-6. * r);
    float w = p.x + TIME * .018 + pan * .0002;
    float a = p.y + .011 * sin(w*8.) + .005*sin(w*29.);
    float b = .5 + .5 * sin(p.y*185. + sin(w*3.+TIME*.24));
    if(r < .185 && (a < .475 || fract(a*33.) > .2))
        dusk = vec3(1.,.95,.69);
    if(fract(a * 9.) < .27*b && sin(w * 10. + floor(a * 9.)*3.) > -.18)
        dusk = mix(dusk, vec3(.99,.52,.35), .36);
    COLOR = vec4(dusk,1.);
}
