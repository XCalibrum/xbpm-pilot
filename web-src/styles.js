// SPDX-License-Identifier: Apache-2.0
/**
 * Style dodatku. XBPM buduje Tailwind tylko z własnych źródeł, więc własne klasy (`xp-`) dodatek niesie sam.
 * Kolory to tokeny platformy, dlatego pilot ma motyw jasny i ciemny bez osobnych reguł.
 */
const CSS = `
.xp-remote{position:relative;display:flex;flex-direction:column;gap:.75rem;width:100%;max-width:30rem;margin-inline:auto;
  padding:.9rem .7rem 1.6rem;border:1px solid rgb(var(--border));border-radius:2rem;
  background:linear-gradient(175deg,rgb(var(--raised)),rgb(var(--bg)) 60%,rgb(var(--raised)));
  box-shadow:0 16px 34px rgb(0 0 0/.18),inset 0 1px 0 rgb(255 255 255/.14)}
.xp-led{width:2.5rem;height:.35rem;margin:0 auto .15rem;border-radius:99px;background:rgb(var(--accent)/.6);
  box-shadow:0 0 8px rgb(var(--accent)/.55)}
.xp-row{display:flex;flex-direction:column;gap:.2rem;min-width:0}
.xp-columns{display:flex;gap:.35rem;align-items:stretch;min-width:0}
.xp-col{flex:1 1 0;min-width:0;display:flex;flex-direction:column;justify-content:center;gap:.55rem}
.xp-editing .xp-row{padding:.2rem;border:1px solid rgb(var(--border));border-radius:1.1rem}
.xp-editing .xp-col{justify-content:flex-start;gap:.5rem;min-height:5rem;padding:.15rem .1rem .35rem;border:1px dashed rgb(var(--field)/.55);
  border-radius:.9rem}
.xp-editing .xp-col.xp-active{border:2px solid rgb(var(--accent));background:rgb(var(--accent)/.07)}
.xp-bar{display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:.1rem}
.xp-tool{display:grid;place-items:center;width:1.5rem;height:1.5rem;flex:none;border-radius:.4rem;color:rgb(var(--muted))}
.xp-tool:hover:not(:disabled){background:rgb(var(--raised));color:rgb(var(--text))}
.xp-tool:disabled{opacity:.35}
.xp-key{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:.1rem;width:100%;min-width:0;
  min-height:3.1rem;padding:.2rem .1rem;overflow:hidden;line-height:1.15;font-size:.95rem;font-weight:600;
  color:rgb(var(--text));background:linear-gradient(180deg,rgb(var(--surface)),rgb(var(--raised)));
  border:1px solid rgb(var(--border));border-radius:.95rem;box-shadow:0 3px 0 rgb(var(--border)),0 5px 9px rgb(0 0 0/.14)}
.xp-key:disabled{cursor:default;color:rgb(var(--muted))}
.xp-key[data-kind=arrow]{border-radius:999px}
.xp-key[data-kind=esc]:not(:disabled){color:rgb(var(--danger))}
.xp-key[data-kind=enter]:not(:disabled){color:rgb(var(--success))}
.xp-key.xp-selected{border-color:rgb(var(--accent));box-shadow:0 0 0 2px rgb(var(--accent)),0 5px 9px rgb(0 0 0/.14)}
.xp-big{font-size:1.25rem}
.xp-cap{display:block;max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:.7rem;font-weight:500}
.xp-drag{touch-action:none;user-select:none;-webkit-user-select:none;cursor:grab}
.xp-newrow{padding:.7rem .5rem;text-align:center;font-size:.75rem;color:rgb(var(--muted));border:1px dashed rgb(var(--field)/.55);
  border-radius:.9rem}
.xp-newrow.xp-over{border-color:rgb(var(--accent));background:rgb(var(--accent)/.12);color:rgb(var(--text))}
.xp-mark{position:absolute;z-index:5;border-radius:99px;background:rgb(var(--accent));pointer-events:none}
.xp-ghost{position:fixed;z-index:2000;transform:translate(-50%,-120%);padding:.35rem .7rem;pointer-events:none;
  white-space:nowrap;font-size:.8rem;font-weight:600;color:rgb(var(--text));background:rgb(var(--surface));
  border:1px solid rgb(var(--accent));border-radius:.6rem;box-shadow:0 8px 20px rgb(0 0 0/.25)}
.xp-wrap{display:flex;flex-wrap:wrap;gap:.45rem}
.xp-remote[data-theme=graphite]{--xp-tone:var(--muted)}
.xp-remote[data-theme=ocean]{--xp-tone:var(--accent)}
.xp-remote[data-theme=forest]{--xp-tone:var(--success)}
.xp-remote[data-theme=sunset]{--xp-tone:var(--warning)}
.xp-remote[data-theme]:not([data-theme=""]){border-color:rgb(var(--xp-tone)/.7);
  background:linear-gradient(175deg,rgb(var(--xp-tone)/.34),rgb(var(--xp-tone)/.1) 55%,rgb(var(--xp-tone)/.28)),rgb(var(--surface))}
.xp-remote[data-theme]:not([data-theme=""]) .xp-led{background:rgb(var(--xp-tone));box-shadow:0 0 8px rgb(var(--xp-tone)/.7)}
.xp-remote[data-theme]:not([data-theme=""]) .xp-key{border-color:rgb(var(--xp-tone)/.55);box-shadow:0 3px 0 rgb(var(--xp-tone)/.45),0 5px 9px rgb(0 0 0/.14)}
.xp-remote[data-theme]:not([data-theme=""]) .xp-key[data-kind=arrow]:not(:disabled){background:linear-gradient(180deg,rgb(var(--surface)),rgb(var(--xp-tone)/.22))}
.xp-remote[data-theme]:not([data-theme=""]) .xp-key.xp-selected{border-color:rgb(var(--accent));box-shadow:0 0 0 2px rgb(var(--accent))}
.xp-value.xp-theme{display:flex;align-items:center;gap:.4rem;font-weight:500;font-size:.8rem}
.xp-swatch{width:.9rem;height:.9rem;border-radius:99px;border:1px solid rgb(var(--border));background:rgb(var(--raised))}
.xp-swatch[data-theme=graphite]{background:rgb(var(--muted))}
.xp-swatch[data-theme=ocean]{background:rgb(var(--accent))}
.xp-swatch[data-theme=forest]{background:rgb(var(--success))}
.xp-swatch[data-theme=sunset]{background:rgb(var(--warning))}
.xp-bound{position:relative}
.xp-bound::before{content:"";position:absolute;top:.3rem;right:.35rem;width:.4rem;height:.4rem;border-radius:99px;background:rgb(var(--success))}
.xp-stage{display:grid;grid-template-columns:minmax(0,1fr);gap:1rem;align-items:start;min-width:0}
@media (min-width:1000px){.xp-stage{grid-template-columns:minmax(0,27rem) minmax(0,1fr)}
  .xp-stage>.xp-remote{position:sticky;top:.5rem}}
.xp-run{position:relative;transition:transform .08s,box-shadow .08s,opacity .2s}
.xp-run:disabled{opacity:.4;box-shadow:none}
.xp-run:hover:not(:disabled){filter:brightness(1.07)}
.xp-run:active:not(:disabled):not([aria-disabled=true]){transform:translateY(3px) scale(.97);box-shadow:none}
.xp-run[data-state=working]{cursor:progress;animation:xp-pulse 1.1s ease-in-out infinite}
.xp-run[data-state=working]::after{content:"";position:absolute;top:.25rem;left:.3rem;width:.7rem;height:.7rem;border-radius:99px;
  border:2px solid rgb(var(--accent)/.3);border-top-color:rgb(var(--accent));animation:xp-spin .7s linear infinite}
.xp-remote .xp-run[data-state=ok]{border-color:rgb(var(--success));box-shadow:0 0 0 3px rgb(var(--success)/.6);animation:xp-ok .6s ease-out}
.xp-remote .xp-run[data-state=error]{border-color:rgb(var(--danger));box-shadow:0 0 0 3px rgb(var(--danger)/.6);animation:xp-shake .45s}
.xp-remote[data-working] .xp-led{animation:xp-blink .8s ease-in-out infinite}
@keyframes xp-pulse{50%{box-shadow:0 0 0 5px rgb(var(--accent)/.35)}}
@keyframes xp-spin{to{transform:rotate(360deg)}}
@keyframes xp-ok{0%{transform:scale(.94)}55%{transform:scale(1.06);box-shadow:0 0 0 9px rgb(var(--success)/.25)}}
@keyframes xp-shake{20%,60%{transform:translateX(-4px)}40%,80%{transform:translateX(4px)}}
@keyframes xp-blink{50%{opacity:.25}}
@media (prefers-reduced-motion:reduce){
  .xp-run,.xp-run::after,.xp-remote .xp-run[data-state],.xp-remote[data-working] .xp-led{animation:none!important;transition:none}
  .xp-run:active:not(:disabled){transform:none}
  .xp-run[data-state=working]{box-shadow:0 0 0 3px rgb(var(--accent)/.6)}}
.xp-face{display:flex;flex:none;flex-direction:column;align-items:center;justify-content:center;width:2.75rem;min-height:2.25rem;
  overflow:hidden;padding:.15rem;font-size:.8rem;font-weight:600;background:rgb(var(--raised));border:1px solid rgb(var(--border));border-radius:.6rem}
.xp-face .xp-big{font-size:.95rem}.xp-face .xp-cap{font-size:.6rem}
.xp-args{font-size:.75rem;color:rgb(var(--muted));max-height:14rem;overflow:auto;overflow-wrap:anywhere}
.xp-pre{max-height:14rem;overflow:auto;padding:.45rem .6rem;white-space:pre-wrap;overflow-wrap:anywhere;font-size:.75rem;
  background:rgb(var(--raised));border-radius:.5rem}
.xp-entry{display:flex;flex-direction:column;gap:.4rem;min-width:0;padding:.6rem;border:1px solid rgb(var(--border));border-radius:.7rem}
.xp-entry[data-state=ok]{border-left:3px solid rgb(var(--success))}
.xp-entry[data-state=error]{border-left:3px solid rgb(var(--danger))}
.xp-entry[data-state=working]{border-left:3px solid rgb(var(--accent))}
.xp-chip{display:inline-flex;align-items:center;gap:.4rem;min-height:2.25rem;padding:.3rem .7rem;font-size:.85rem;
  color:rgb(var(--text));background:rgb(var(--raised));border:1px solid rgb(var(--border));border-radius:.6rem}
.xp-chip:hover:not(:disabled){border-color:rgb(var(--accent)/.7)}
.xp-chip:disabled{opacity:.4;cursor:not-allowed}
.xp-value{display:grid;place-items:center;min-width:2.5rem;height:2.5rem;padding:0 .4rem;font-size:.9rem;font-weight:600;
  color:rgb(var(--text));background:rgb(var(--raised));border:1px solid rgb(var(--border));border-radius:.6rem}
.xp-value[aria-checked=true]{border-color:rgb(var(--accent));background:rgb(var(--accent)/.2)}
.xp-value:disabled{opacity:.3;cursor:not-allowed;text-decoration:line-through}
`;

export function ensureStyles() {
  if (typeof document === "undefined" || document.getElementById("xbpm-pilot-styles")) return;
  const style = document.createElement("style");
  style.id = "xbpm-pilot-styles";
  style.textContent = CSS;
  document.head.appendChild(style);
}
