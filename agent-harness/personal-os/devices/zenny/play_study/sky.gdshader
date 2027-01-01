shader_type canvas_item;
uniform vec4 zenith : source_color;
uniform vec4 horizon : source_color;
uniform float pan;
uniform float glare;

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
    // Break the upper gradient with stationary point lights on a slow parallax plane.
    vec2 cell = floor((p + vec2(pan * .000018,0.)) * vec2(48., 38.));
    float seed = fract(sin(dot(cell, vec2(19.31, 7.23))) * 685.41);
    vec2 dot_uv = fract((p + vec2(pan * .000018,0.)) * vec2(48.,38.));
    float star_mask = (1. - smoothstep(.01,.18,length(dot_uv-.5))) * step(.86,seed);
    dusk += vec3(.74,.92,1.) * star_mask * (1.-smoothstep(.09,.33,p.y));
    dusk += vec3(.03,.13,.12) * glare * smoothstep(.45,1.,p.y);
    COLOR = vec4(dusk,1.);
}
