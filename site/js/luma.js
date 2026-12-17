/* MOONSHID — luma reveal. A WebGL2 layer that shows the type where the CURRENT video frame is brightest
   first, with the same formula as the film's own wipe (tools/seq.py): m = clamp((p(1+soft) - (1-L)) / soft).
   The beams of light (s5-walk) and the mandala's bright ornament (s4 pattern lock) carry the words in.
   Decorative only: the DOM copy stays in the document for screen readers. If WebGL2 is missing, ok=false
   and the site falls back to the DOM 'develop' behaviour. */
(function (root) {
  'use strict';
  const VS = `#version 300 es
  in vec2 a; void main() { gl_Position = vec4(a, 0., 1.); }`;
  const FS = `#version 300 es
  precision highp float;
  uniform sampler2D uText, uVid;
  uniform vec2 uRes;            // css px
  uniform float uDpr, uP, uSoft;
  uniform vec4 uCover;          // ox, oy, dw, dh (css px) of the video under object-fit: cover
  uniform mat3 uInv;            // screen css px -> rest-layout css px (inverse of the ride transform)
  out vec4 o;
  float lum(vec3 c) { return dot(c, vec3(.299, .587, .114)); }
  void main() {
    vec2 p = vec2(gl_FragCoord.x, uRes.y * uDpr - gl_FragCoord.y) / uDpr;
    vec2 rp = (uInv * vec3(p, 1.)).xy;
    vec4 tx = texture(uText, rp / uRes);
    if (tx.a < .002) discard;
    vec2 vuv = clamp((p - uCover.xy) / uCover.zw, 0., 1.);
    float L = lum(textureLod(uVid, vuv, 4.5).rgb);
    float lo = 1., hi = 0.;
    for (int i = 0; i < 5; i++) for (int j = 0; j < 5; j++) {
      float s = lum(textureLod(uVid, (vec2(float(i), float(j)) + .5) / 5., 6.5).rgb);
      lo = min(lo, s); hi = max(hi, s);
    }
    float Ln = clamp((L - lo) / max(.001, hi - lo), 0., 1.);
    float m = clamp((uP * (1. + uSoft) - (1. - Ln)) / uSoft, 0., 1.);
    o = tx * m;
  }`;

  function create(canvas, video) {
    const api = { ok: false, setText() {}, draw() {}, clear() {} };
    let gl;
    try { gl = canvas.getContext('webgl2', { premultipliedAlpha: true, alpha: true, antialias: false }); } catch (e) { gl = null; }
    if (!gl) return api;
    const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; };
    let prog;
    try {
      prog = gl.createProgram();
      gl.attachShader(prog, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FS));
      gl.linkProgram(prog);
      if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
    } catch (e) { console.warn('luma: fallback', e); return api; }
    gl.useProgram(prog);
    const buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(prog, 'a');
    gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    const U = n => gl.getUniformLocation(prog, n);
    const u = { text: U('uText'), vid: U('uVid'), res: U('uRes'), dpr: U('uDpr'), p: U('uP'), soft: U('uSoft'), cover: U('uCover'), inv: U('uInv') };
    const tex = () => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); return t; };
    const tVid = tex(); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    const texts = {};          // id -> {tex}
    const scratch = document.createElement('canvas');
    let W = 1, H = 1, dpr = 1, drawn = false;

    api.ok = true;
    /* items: [{text, font, color, x, y, ls}] in css px at the rest layout (y = alphabetic baseline) */
    api.setText = (id, items, w, h, d) => {
      W = w; H = h; dpr = d;
      canvas.width = Math.round(w * d); canvas.height = Math.round(h * d);
      scratch.width = canvas.width; scratch.height = canvas.height;
      const ctx = scratch.getContext('2d');
      ctx.setTransform(d, 0, 0, d, 0, 0); ctx.clearRect(0, 0, w, h);
      for (const it of items) {
        ctx.font = it.font; ctx.fillStyle = it.color;
        if ('letterSpacing' in ctx) ctx.letterSpacing = it.ls || '0px';
        ctx.fillText(it.text, it.x, it.y);
      }
      const t = (texts[id] && texts[id].tex) || tex();
      gl.bindTexture(gl.TEXTURE_2D, t);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, scratch);
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
      texts[id] = { tex: t };
    };
    /* p: reveal progress 0..1; cv: cover(); inv: [a,b,c,d,e,f] for x' = a x + c y + e, y' = b x + d y + f */
    api.draw = (id, p, cv, inv, soft) => {
      const T = texts[id];
      if (!T || video.readyState < 2) return false;
      gl.viewport(0, 0, canvas.width, canvas.height);
      gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
      gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, tVid);
      try { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, video); gl.generateMipmap(gl.TEXTURE_2D); }
      catch (e) { return false; }
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, T.tex);
      gl.uniform1i(u.text, 0); gl.uniform1i(u.vid, 1);
      gl.uniform2f(u.res, W, H); gl.uniform1f(u.dpr, dpr); gl.uniform1f(u.p, p); gl.uniform1f(u.soft, soft || .3);
      gl.uniform4f(u.cover, cv.ox, cv.oy, cv.dw, cv.dh);
      gl.uniformMatrix3fv(u.inv, false, new Float32Array([inv[0], inv[1], 0, inv[2], inv[3], 0, inv[4], inv[5], 1]));
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      drawn = true;
      return true;
    };
    api.clear = () => { if (!drawn) return; gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); drawn = false; };
    return api;
  }
  root.MoonLuma = { create };
})(typeof self !== 'undefined' ? self : this);
