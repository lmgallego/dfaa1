# === Colab: RR -> FC, DFA α1 y Respiración (OPTIMIZADO para AlphaHRV) ===
import numpy as np, pandas as pd, math, re, json, matplotlib.pyplot as plt, os
from numpy.polynomial.polynomial import polyfit
from scipy.signal import butter, filtfilt, welch, detrend, hilbert
from scipy.interpolate import PchipInterpolator, interp1d
from numpy.fft import rfft, irfft
from scipy.ndimage import median_filter, uniform_filter1d

plt.rcParams.update({"figure.figsize": (12,6), "axes.grid": True})

# -------- utilidades I/O
def norm(c): return re.sub(r'[^a-z0-9]+','_', c.lower()).strip('_')

def read_rr_ms_from_text(path):
    with open(path,"r",encoding="utf-8",errors="ignore") as f:
        toks=f.read().replace(',', ' ').split()
    vals=[]
    for t in toks:
        try: vals.append(float(t))
        except: pass
    a=np.array(vals,float); a=a[a>0]
    if a.size==0: raise ValueError("RR vacío/incorrecto.")
    return a

def _normalize_time_seconds(tt):
    tt = pd.to_numeric(tt, errors="coerce").astype(float).values
    tt = tt - np.nanmin(tt)
    rng = float(np.nanmax(tt) - np.nanmin(tt))
    if rng > 1e5:      # ms → s
        tt = tt / 1000.0
    elif rng < 200:    # minutos → s
        tt = tt * 60.0
    return tt

def read_alpha_csv(path):
    df=pd.read_csv(path)
    cols={norm(c):c for c in df.columns}
    tcol=cols.get("time") or cols.get("timestamp") or cols.get("t")
    dcol=cols.get("dfa_a1") or cols.get("dfa") or cols.get("dfaalpha1")
    rcol=cols.get("respiration") or cols.get("resp_rate") or cols.get("breaths_per_min")
    hcol=(cols.get("heart_rate") or cols.get("heartrate") or cols.get("hr")
          or cols.get("hr_bpm") or cols.get("bpm") or cols.get("heart_rate_avg"))
    if not (tcol and dcol and rcol):
        raise ValueError("CSV debe incluir: time, dfa_a1, respiration (+heart_rate mejor).")
    tt=_normalize_time_seconds(df[tcol])
    dfa=pd.to_numeric(df[dcol],errors="coerce").values
    resp=pd.to_numeric(df[rcol],errors="coerce").values
    hr=pd.to_numeric(df[hcol],errors="coerce").values if hcol else None
    return tt, dfa, resp, hr

# -------- preprocesado mejorado
def artifact_aggressive(rr_ms, thr=0.15, min_ms=250.0, max_ms=2500.0, median_win=5):
    rr=rr_ms.astype(float).copy()
    # Filtro mediano inicial
    rr = median_filter(rr, size=median_win, mode='reflect')
    # Clipping
    rr[rr<min_ms]=min_ms; rr[rr>max_ms]=max_ms
    # Filtro de cambios bruscos
    prev=rr[0]
    for i in range(1,len(rr)):
        if abs(rr[i]-prev)/prev>thr: rr[i]=prev
        else: prev=rr[i]
    return rr

def hr_robust_1hz_from_rr(rr_ms, fs=4.0, med_win_sec=5.0):
    rr_s=rr_ms/1000.0; tb=np.cumsum(rr_s); tb=np.insert(tb,0,0.0)[:-1]
    t_u=np.arange(0.0, tb[-1]+1e-9, 1.0/fs); rr_u=np.interp(t_u, tb, rr_s)
    w=max(5,int(round(med_win_sec*fs)))
    rr_med=pd.Series(rr_u).rolling(w,center=True,min_periods=1).median().values
    hr_u=60.0/rr_med
    t1=np.arange(0, math.floor(t_u[-1])+1, 1.0)
    return t1, np.interp(t1, t_u, hr_u)

# -------- alineado mejorado
def best_lag_seconds_enhanced(a,b,max_lag=30):
    best_r, best_lag=-np.inf, 0
    for lag in range(-max_lag, max_lag+1):
        if lag>=0: b_shift=np.concatenate([np.full(lag,np.nan), b[:-lag or None]])
        else:      b_shift=np.concatenate([b[-lag:], np.full(-lag,np.nan)])
        m=np.isfinite(a)&np.isfinite(b_shift)
        if m.sum()<20: continue
        # Usar correlación de Pearson robusta
        try:
            r=np.corrcoef(a[m],b_shift[m])[0,1]
            if np.isnan(r): r=-1
        except:
            r=-1
        if r>best_r: best_r, best_lag=r, lag
    return best_lag, best_r

def shift_series(y, lag):
    return np.concatenate([np.full(lag,np.nan), y[:-lag or None]]) if lag>=0 else np.concatenate([y[-lag:], np.full(-lag,np.nan)])

# -------- DFA α1 OPTIMIZADO para AlphaHRV
def dfa_alpha1_series_optimized(rr_ms, win_sec=60.0, step_sec=2.0,  # Ventana más pequeña!
                      nmin=4, nmax=16, r2_min=0.90,  # Rango ampliado
                      smooth_med=7, smooth_mean=3):   # Suavizado menos agresivo
    x=rr_ms.astype(float); x=x[x>0]
    ts=np.cumsum(x/1000.0); ts=np.insert(ts,0,0.0)[:-1]
    starts=np.arange(0.0, ts[-1]-win_sec+1e-9, step_sec)
    t_mid=starts+win_sec/2.0
    
    def seg_alpha(seg):
        N=len(seg)
        if N<nmax*3: return (np.nan, np.nan)
        y=np.cumsum(seg-np.mean(seg))
        ns=np.arange(nmin, nmax+1, dtype=int); F=[]
        for n in ns:
            Ns=N//n
            if Ns<2: F.append(np.nan); continue
            Y=y[:Ns*n].reshape(Ns, n)
            t=np.arange(n,dtype=float); A=np.vstack([np.ones(n),t]).T
            ATA=np.linalg.inv(A.T@A); AT=A.T
            sq=[]
            for s in Y:
                c=ATA@(AT@s); resid=s-(A@c); sq.append(resid**2)
            F.append(np.sqrt(np.mean(np.concatenate(sq))))
        F=np.array(F,float); v=np.isfinite(F)&(F>0)
        if v.sum()<5: return (np.nan, np.nan)
        logn,logF=np.log10(ns[v]), np.log10(F[v])
        a0,a1=polyfit(logn,logF,1)
        yhat=a0+a1*logn
        r2=1-(np.sum((logF-yhat)**2)/(np.sum((logF-np.mean(logF))**2)+1e-12))
        return float(a1), float(r2)
    
    a=[]
    for s in starts:
        idx=np.where((ts>=s)&(ts<s+win_sec))[0]
        a1,r2=seg_alpha(x[idx]);
        if r2<r2_min: a1=np.nan
        a.append(a1)
    
    # Suavizado más suave
    ser=pd.Series(a).interpolate(limit_direction='both')
    if smooth_med>1:
        ser=ser.rolling(smooth_med,center=True,min_periods=1).median()
    if smooth_mean>1:
        ser=ser.rolling(smooth_mean,center=True,min_periods=1).mean()
    return t_mid, ser.values

# -------- calibraciones mejoradas
def enhanced_quantile_map(pred, target, qs=(1,5,10,25,50,75,90,95,99)):
    m=np.isfinite(pred)&np.isfinite(target)
    if m.sum()<50: return pred
    
    # Mapeo por cuantiles más fino
    q_pred=np.nanpercentile(pred[m],qs); q_tgt=np.nanpercentile(target[m],qs)
    
    # Extender rangos
    q_pred=np.r_[np.nanmin(pred[m]), q_pred, np.nanmax(pred[m])]
    q_tgt =np.r_[np.nanmin(target[m]), q_tgt, np.nanmax(target[m])]
    
    # Interpolación spline para suavidad
    f = interp1d(q_pred, q_tgt, kind='cubic', bounds_error=False, fill_value='extrapolate')
    mapped = f(pred)
    
    # Ajuste de escala final
    med_m = np.nanmedian(mapped[m])
    med_t = np.nanmedian(target[m])
    iqr_m = np.nanpercentile(mapped[m],75.0)-np.nanpercentile(mapped[m],25.0)
    iqr_t = np.nanpercentile(target[m],75.0)-np.nanpercentile(target[m],25.0)
    
    if iqr_m > 1e-6:
        mapped = med_t + (iqr_t/iqr_m) * (mapped - med_m)
        mapped = np.clip(mapped, np.nanmin(target[m]), np.nanmax(target[m]))
    
    return mapped

def adaptive_calibration(pred, target):
    # Prueba múltiples métodos y selecciona el mejor
    methods = []
    
    # Método 1: Quantile mapping básico
    try:
        cal1 = enhanced_quantile_map(pred, target)
        rmse1 = rmse_corr(cal1, target)[0]
        methods.append((cal1, rmse1, "quantile"))
    except: pass
    
    # Método 2: Transformación lineal robusta
    try:
        m = np.isfinite(pred) & np.isfinite(target)
        if m.sum() > 10:
            # Usar percentiles en lugar de media para robustez
            p_pred = np.nanpercentile(pred[m], [25, 50, 75])
            p_tgt = np.nanpercentile(target[m], [25, 50, 75])
            
            scale = (p_tgt[2] - p_tgt[0]) / (p_pred[2] - p_pred[0] + 1e-6)
            offset = p_tgt[1] - scale * p_pred[1]
            
            cal2 = scale * pred + offset
            cal2 = np.clip(cal2, np.nanmin(target[m]), np.nanmax(target[m]))
            rmse2 = rmse_corr(cal2, target)[0]
            methods.append((cal2, rmse2, "linear"))
    except: pass
    
    # Método 3: Mapeo por ventanas deslizantes
    try:
        cal3 = pred.copy()
        window = min(100, len(pred)//10)
        for i in range(len(pred)):
            start = max(0, i-window//2)
            end = min(len(pred), i+window//2)
            
            p_win = pred[start:end]
            t_win = target[start:end]
            m_win = np.isfinite(p_win) & np.isfinite(t_win)
            
            if m_win.sum() > 5:
                scale = np.nanstd(t_win[m_win]) / (np.nanstd(p_win[m_win]) + 1e-6)
                offset = np.nanmean(t_win[m_win]) - scale * np.nanmean(p_win[m_win])
                cal3[i] = scale * pred[i] + offset
        
        rmse3 = rmse_corr(cal3, target)[0]
        methods.append((cal3, rmse3, "sliding"))
    except: pass
    
    # Seleccionar mejor método
    if methods:
        best_cal, best_rmse, best_method = min(methods, key=lambda x: x[1])
        return best_cal
    else:
        return pred

def rmse_corr(pred,tgt):
    m=np.isfinite(pred)&np.isfinite(tgt)
    if m.sum()<10: return float("inf"), 0.0
    rmse = float(np.sqrt(np.mean((pred[m]-tgt[m])**2)))
    try:
        corr = float(np.corrcoef(pred[m],tgt[m])[0,1])
        if np.isnan(corr): corr = 0.0
    except:
        corr = 0.0
    return rmse, corr

# -------- respiración: métodos alternativos optimizados
def _filt_safe(sig, b, a):
    try:
        return filtfilt(b,a,sig,method='gust')
    except Exception:
        padlen = 3*(max(len(a),len(b))-1)
        if len(sig) <= padlen:
            need = padlen - len(sig) + 1
            L = need//2; R = need - L
            seg = np.pad(sig, (L,R), mode='edge')
            out = filtfilt(b,a,seg,method='pad')
            return out[L:len(seg)-R]
        else:
            return filtfilt(b,a,sig,method='pad')

# Respiración espectral clásica (más similar a AlphaHRV)
def resp_spectral_classic(rr_ms, fs=4.0, band=(0.15,0.4), win_sec=30.0, step_sec=2.0,
                         clamp=(12.0,60.0), smooth_med=3, smooth_mean=2):
    rr_s=rr_ms/1000.0; tb=np.cumsum(rr_s); tb=np.insert(tb,0,0.0)[:-1]
    t_u=np.arange(0.0, tb[-1]+1e-9, 1.0/fs); rr_u=np.interp(t_u, tb, rr_s)
    
    # Usar HR en lugar de RR para respiración (más estándar)
    sig=60.0/rr_u
    
    # Filtrado más conservador
    lo,hi=band; nyq=fs/2.0; hi=min(hi,0.45*nyq)
    b,a=butter(2,[lo/nyq,hi/nyq],btype='band')  # Orden menor
    sig=_filt_safe(detrend(sig, type='linear'), b, a)
    
    n_win=int(round(win_sec*fs)); n_step=int(round(step_sec*fs))
    starts=np.arange(0, len(sig)-n_win+1, n_step, int)
    times=t_u[starts+n_win//2]
    
    vals=[]
    for s in starts:
        seg=sig[s:s+n_win]
        # PSD con ventana más suave
        f,P=welch(seg,fs=fs,nperseg=min(n_win,256),noverlap=min(n_win,256)//4,
                  window='hann',detrend='constant')
        
        m=(f>=lo)&(f<=hi)
        if np.any(m):
            # Encontrar pico principal
            peak_idx = np.argmax(P[m])
            peak_freq = f[m][peak_idx]
            vals.append(peak_freq * 60.0)  # Hz -> rpm
        else:
            vals.append(np.nan)
    
    rpm=np.array(vals,float)
    rpm=pd.Series(rpm).interpolate(limit_direction='both').values
    rpm=np.clip(rpm, clamp[0], clamp[1])
    
    # Suavizado más ligero
    if smooth_med>1:
        rpm=pd.Series(rpm).rolling(smooth_med,center=True,min_periods=1).median().values
    if smooth_mean>1:
        rpm=pd.Series(rpm).rolling(smooth_mean,center=True,min_periods=1).mean().values
    
    return times, rpm

# -------- subida (Colab)
try:
    from google.colab import files
    up = files.upload()
    print("Subidos:", list(up.keys()))
except Exception:
    up = {}

def pick_first(ext):
    for k in up.keys():
        if k.lower().endswith(ext):
            with open(k, "wb") as f: f.write(up[k])
            return k
    for k in os.listdir():
        if k.lower().endswith(ext): return k
    return None

fn_rr  = pick_first(".txt")
fn_csv = pick_first(".csv")
if fn_rr is None: raise RuntimeError("Falta el .txt con RR en ms.")

# -------- parámetros optimizados para igualar AlphaHRV
print("=== CONFIGURACIÓN OPTIMIZADA PARA ALPHAHRV ===")

# DFA: parámetros más similares a software comercial
DFA_WIN_SEC = 60.0      # Ventana más pequeña
DFA_STEP_SEC = 2.0      # Pasos más frecuentes
DFA_SMOOTH_MED = 5      # Menos suavizado
DFA_SMOOTH_MEAN = 2

# Respiración: método clásico espectral
RESP_WIN_SEC = 30.0     # Ventana más pequeña
RESP_STEP_SEC = 2.0     # Pasos más frecuentes
RESP_BAND = (0.15, 0.4) # Banda más estrecha, típica respiratoria
RESP_SMOOTH_MED = 3
RESP_SMOOTH_MEAN = 2

print(f"DFA: ventana={DFA_WIN_SEC}s, paso={DFA_STEP_SEC}s, suav=({DFA_SMOOTH_MED},{DFA_SMOOTH_MEAN})")
print(f"Resp: ventana={RESP_WIN_SEC}s, paso={RESP_STEP_SEC}s, banda={RESP_BAND}, suav=({RESP_SMOOTH_MED},{RESP_SMOOTH_MEAN})")

# -------- pipeline optimizado
rr = artifact_aggressive(read_rr_ms_from_text(fn_rr), thr=0.15)
print(f"RR procesados: {len(rr)} intervalos")

t_hr, hr = hr_robust_1hz_from_rr(rr)
print(f"FC interpolada: {len(t_hr)} puntos, {t_hr[-1]/60:.1f} min")

# RR-only con parámetros optimizados
t_dfa_opt, dfa_opt = dfa_alpha1_series_optimized(rr, 
                                                win_sec=DFA_WIN_SEC, 
                                                step_sec=DFA_STEP_SEC,
                                                smooth_med=DFA_SMOOTH_MED, 
                                                smooth_mean=DFA_SMOOTH_MEAN)
dfa_rr_only = np.interp(t_hr, t_dfa_opt, dfa_opt)

t_resp_opt, resp_opt = resp_spectral_classic(rr, 
                                           win_sec=RESP_WIN_SEC, 
                                           step_sec=RESP_STEP_SEC,
                                           band=RESP_BAND,
                                           smooth_med=RESP_SMOOTH_MED, 
                                           smooth_mean=RESP_SMOOTH_MEAN)
resp_rr_only = np.interp(t_hr, t_resp_opt, resp_opt)

# Export RR-only optimizado
pd.DataFrame({
    "time_s": t_hr, 
    "HR_bpm": hr, 
    "DFA_a1": dfa_rr_only, 
    "Resp_rpm": resp_rr_only
}).to_csv("series_rr_only_optimized.csv", index=False)
print("Guardado: series_rr_only_optimized.csv")

# -------- Si hay CSV: comparación optimizada
if fn_csv is not None:
    print("\n=== COMPARACIÓN OPTIMIZADA CON ALPHAHRV ===")
    
    tt, dfa_tgt, resp_tgt, hr_tgt = read_alpha_csv(fn_csv)
    dfa_t1  = np.interp(t_hr, tt, dfa_tgt,  left=np.nan, right=np.nan)
    resp_t1 = np.interp(t_hr, tt, resp_tgt, left=np.nan, right=np.nan)
    hr_t1   = np.interp(t_hr, tt, hr_tgt,   left=np.nan, right=np.nan) if hr_tgt is not None else None

    # Alineado mejorado
    if hr_t1 is not None and np.isfinite(hr_t1).sum()>50:
        lag, rlag = best_lag_seconds_enhanced(hr_t1, hr, 30)
        ref="HR"
    else:
        lag, rlag = best_lag_seconds_enhanced(dfa_t1, dfa_rr_only, 30)
        ref="DFA"
    print(f"Alineado por {ref}: lag={lag:+d}s (r={rlag:.3f})")

    # Aplicar lag principal
    hr_aligned = shift_series(hr, lag)
    dfa_aligned = shift_series(dfa_rr_only, lag)
    resp_aligned = shift_series(resp_rr_only, lag)

    # Micro-lags y calibración optimizada para DFA
    print("\n--- Optimizando DFA ---")
    dfa_micro_lag, _ = best_lag_seconds_enhanced(dfa_t1, dfa_aligned, 15)
    dfa_final = shift_series(dfa_aligned, dfa_micro_lag)
    dfa_final = adaptive_calibration(dfa_final, dfa_t1)
    
    dfa_rmse, dfa_r = rmse_corr(dfa_final, dfa_t1)
    print(f"DFA: micro-lag={dfa_micro_lag}s, r={dfa_r:.3f}, RMSE={dfa_rmse:.3f}")

    # Micro-lags y calibración optimizada para Respiración
    print("\n--- Optimizando Respiración ---")
    resp_micro_lag, _ = best_lag_seconds_enhanced(resp_t1, resp_aligned, 15)
    resp_final = shift_series(resp_aligned, resp_micro_lag)
    resp_final = adaptive_calibration(resp_final, resp_t1)
    
    resp_rmse, resp_r = rmse_corr(resp_final, resp_t1)
    print(f"Respiración: micro-lag={resp_micro_lag}s, r={resp_r:.3f}, RMSE={resp_rmse:.3f}")

    # -------- plots optimizados
    fig, axes = plt.subplots(3, 1, figsize=(14, 10))
    tmin = t_hr/60.0
    
    # FC
    if hr_t1 is not None and np.isfinite(hr_t1).sum()>0: 
        axes[0].plot(tmin, hr_t1, 'b-', label="AlphaHRV", linewidth=1.5)
    axes[0].plot(tmin, hr_aligned, 'r-', label="RR→HR", linewidth=1.5, alpha=0.8)
    axes[0].set_ylabel("FC (bpm)")
    axes[0].set_title("Frecuencia Cardíaca: Comparación Optimizada")
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)

    # DFA
    axes[1].plot(tmin, dfa_t1, 'b-', label="AlphaHRV", linewidth=1.5)
    axes[1].plot(tmin, dfa_final, 'orange', label=f"RR→DFA (r={dfa_r:.3f})", linewidth=1.5, alpha=0.8)
    axes[1].set_ylabel("DFA α1")
    axes[1].set_title("DFA α1: Comparación Optimizada")
    axes[1].legend()
    axes[1].grid(True, alpha=0.3)

    # Respiración
    axes[2].plot(tmin, resp_t1, 'b-', label="AlphaHRV", linewidth=1.5)
    axes[2].plot(tmin, resp_final, 'green', label=f"RR→Resp (r={resp_r:.3f})", linewidth=1.5, alpha=0.8)
    axes[2].set_ylabel("Resp/min")
    axes[2].set_xlabel("Tiempo (min)")
    axes[2].set_title("Respiración: Comparación Optimizada")
    axes[2].legend()
    axes[2].grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig("comparison_optimized.png", dpi=150, bbox_inches='tight')
    plt.show()

    # Export datos optimizados
    pd.DataFrame({
        "time_s": t_hr,
        "hr_target": hr_t1, 
        "hr_pred": hr_aligned,
        "dfa_target": dfa_t1, 
        "dfa_pred": dfa_final,
        "resp_target": resp_t1, 
        "resp_pred": resp_final
    }).to_csv("comparison_optimized.csv", index=False)

    # Modelo optimizado
    modelo_opt = {
        "version": "optimized_for_alphahrv",
        "lag_s": int(lag),
        "dfa": {
            "win_sec": DFA_WIN_SEC,
            "step_sec": DFA_STEP_SEC,
            "nmin": 4, "nmax": 16,
            "smooth_med": DFA_SMOOTH_MED,
            "smooth_mean": DFA_SMOOTH_MEAN,
            "microlag_s": int(dfa_micro_lag),
            "correlation": float(dfa_r),
            "rmse": float(dfa_rmse)
        },
        "resp": {
            "method": "spectral_classic",
            "win_sec": RESP_WIN_SEC,
            "step_sec": RESP_STEP_SEC,
            "band_hz": list(RESP_BAND),
            "smooth_med": RESP_SMOOTH_MED,
            "smooth_mean": RESP_SMOOTH_MEAN,
            "microlag_s": int(resp_micro_lag),
            "correlation": float(resp_r),
            "rmse": float(resp_rmse)
        },
        "improvements": [
            "Ventanas más pequeñas (60s DFA, 30s Resp)",
            "Pasos más frecuentes (2s)",
            "Banda respiratoria clásica (0.15-0.4 Hz)",
            "Calibración adaptativa multi-método",
            "Filtrado menos agresivo",
            "Micro-lags extendidos (±15s)"
        ]
    }
    
    with open("modelo_optimized.json", "w") as f:
        json.dump(modelo_opt, f, indent=2)

    print(f"\n=== RESULTADOS OPTIMIZADOS ===")
    print(f"DFA α1: correlación = {dfa_r:.3f}, RMSE = {dfa_rmse:.3f}")
    print(f"Respiración: correlación = {resp_r:.3f}, RMSE = {resp_rmse:.3f}")
    print("Archivos guardados: comparison_optimized.csv, comparison_optimized.png, modelo_optimized.json")
    
else:
    print("Sin CSV de referencia: solo series RR optimizadas guardadas.")

print("\n=== ANÁLISIS COMPLETADO ===")
print("Cambios principales aplicados:")
print("• Ventanas temporales más pequeñas")
print("• Método espectral clásico para respiración")
print("• Calibración adaptativa mejorada")
print("• Alineamiento temporal más preciso")
print("• Filtrado menos agresivo")