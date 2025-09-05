# === Módulo de Procesamiento DFA - Análisis HRV ===
# Mantiene todos los algoritmos originales del script dfa.py

import numpy as np
import pandas as pd
import math
import re
import json
from numpy.polynomial.polynomial import polyfit
from scipy.signal import butter, filtfilt, welch, detrend
from scipy.interpolate import interp1d
from scipy.ndimage import median_filter

class DFAProcessor:
    """Procesador de análisis DFA optimizado para AlphaHRV"""
    
    def __init__(self):
        # Parámetros optimizados para igualar AlphaHRV
        self.dfa_params = {
            'win_sec': 60.0,
            'step_sec': 2.0,
            'nmin': 4,
            'nmax': 16,
            'r2_min': 0.90,
            'smooth_med': 5,
            'smooth_mean': 2
        }
        
        self.resp_params = {
            'win_sec': 30.0,
            'step_sec': 2.0,
            'band_hz': [0.15, 0.4],
            'smooth_med': 3,
            'smooth_mean': 2,
            'clamp_rpm': [12.0, 60.0]
        }
        
        self.preprocessing_params = {
            'artifact_threshold': 0.15,
            'min_rr_ms': 250.0,
            'max_rr_ms': 2500.0,
            'median_filter_size': 5
        }
    
    def read_rr_ms_from_text(self, file_content):
        """Lee intervalos RR desde contenido de archivo de texto"""
        toks = file_content.replace(',', ' ').split()
        vals = []
        for t in toks:
            try:
                vals.append(float(t))
            except:
                pass
        a = np.array(vals, float)
        a = a[a > 0]
        if a.size == 0:
            raise ValueError("RR vacío/incorrecto.")
        return a
    
    def _normalize_time_seconds(self, tt):
        """Normaliza tiempo a segundos"""
        tt = pd.to_numeric(tt, errors="coerce").astype(float).values
        tt = tt - np.nanmin(tt)
        rng = float(np.nanmax(tt) - np.nanmin(tt))
        if rng > 1e5:  # ms → s
            tt = tt / 1000.0
        elif rng < 200:  # minutos → s
            tt = tt * 60.0
        return tt
    
    def read_alpha_csv(self, df):
        """Lee datos de referencia AlphaHRV desde DataFrame"""
        def norm(c):
            return re.sub(r'[^a-z0-9]+', '_', c.lower()).strip('_')
        
        cols = {norm(c): c for c in df.columns}
        tcol = cols.get("time") or cols.get("timestamp") or cols.get("t")
        dcol = cols.get("dfa_a1") or cols.get("dfa") or cols.get("dfaalpha1")
        rcol = cols.get("respiration") or cols.get("resp_rate") or cols.get("breaths_per_min")
        hcol = (cols.get("heart_rate") or cols.get("heartrate") or cols.get("hr")
                or cols.get("hr_bpm") or cols.get("bpm") or cols.get("heart_rate_avg"))
        
        if not (tcol and dcol and rcol):
            raise ValueError("CSV debe incluir: time, dfa_a1, respiration (+heart_rate mejor).")
        
        tt = self._normalize_time_seconds(df[tcol])
        dfa = pd.to_numeric(df[dcol], errors="coerce").values
        resp = pd.to_numeric(df[rcol], errors="coerce").values
        hr = pd.to_numeric(df[hcol], errors="coerce").values if hcol else None
        
        return tt, dfa, resp, hr
    
    def artifact_aggressive(self, rr_ms, thr=None, min_ms=None, max_ms=None, median_win=None):
        """Preprocesado de artefactos mejorado"""
        if thr is None:
            thr = self.preprocessing_params['artifact_threshold']
        if min_ms is None:
            min_ms = self.preprocessing_params['min_rr_ms']
        if max_ms is None:
            max_ms = self.preprocessing_params['max_rr_ms']
        if median_win is None:
            median_win = self.preprocessing_params['median_filter_size']
        
        rr = rr_ms.astype(float).copy()
        # Filtro mediano inicial
        rr = median_filter(rr, size=median_win, mode='reflect')
        # Clipping
        rr[rr < min_ms] = min_ms
        rr[rr > max_ms] = max_ms
        # Filtro de cambios bruscos
        prev = rr[0]
        for i in range(1, len(rr)):
            if abs(rr[i] - prev) / prev > thr:
                rr[i] = prev
            else:
                prev = rr[i]
        return rr
    
    def hr_robust_1hz_from_rr(self, rr_ms, fs=4.0, med_win_sec=5.0):
        """Calcula frecuencia cardíaca robusta desde intervalos RR"""
        rr_s = rr_ms / 1000.0
        tb = np.cumsum(rr_s)
        tb = np.insert(tb, 0, 0.0)[:-1]
        t_u = np.arange(0.0, tb[-1] + 1e-9, 1.0 / fs)
        rr_u = np.interp(t_u, tb, rr_s)
        w = max(5, int(round(med_win_sec * fs)))
        rr_med = pd.Series(rr_u).rolling(w, center=True, min_periods=1).median().values
        hr_u = 60.0 / rr_med
        t1 = np.arange(0, math.floor(t_u[-1]) + 1, 1.0)
        return t1, np.interp(t1, t_u, hr_u)
    
    def best_lag_seconds_enhanced(self, a, b, max_lag=30):
        """Encuentra el mejor desfase temporal entre dos series"""
        best_r, best_lag = -np.inf, 0
        for lag in range(-max_lag, max_lag + 1):
            if lag >= 0:
                b_shift = np.concatenate([np.full(lag, np.nan), b[:-lag or None]])
            else:
                b_shift = np.concatenate([b[-lag:], np.full(-lag, np.nan)])
            m = np.isfinite(a) & np.isfinite(b_shift)
            if m.sum() < 20:
                continue
            try:
                r = np.corrcoef(a[m], b_shift[m])[0, 1]
                if np.isnan(r):
                    r = -1
            except:
                r = -1
            if r > best_r:
                best_r, best_lag = r, lag
        return best_lag, best_r
    
    def shift_series(self, y, lag):
        """Aplica desfase temporal a una serie"""
        if lag >= 0:
            return np.concatenate([np.full(lag, np.nan), y[:-lag or None]])
        else:
            return np.concatenate([y[-lag:], np.full(-lag, np.nan)])
    
    def dfa_alpha1_series_optimized(self, rr_ms, win_sec=None, step_sec=None, 
                                   nmin=None, nmax=None, r2_min=None,
                                   smooth_med=None, smooth_mean=None):
        """Cálculo DFA α1 optimizado para AlphaHRV"""
        # Usar parámetros por defecto si no se especifican
        if win_sec is None:
            win_sec = self.dfa_params['win_sec']
        if step_sec is None:
            step_sec = self.dfa_params['step_sec']
        if nmin is None:
            nmin = self.dfa_params['nmin']
        if nmax is None:
            nmax = self.dfa_params['nmax']
        if r2_min is None:
            r2_min = self.dfa_params['r2_min']
        if smooth_med is None:
            smooth_med = self.dfa_params['smooth_med']
        if smooth_mean is None:
            smooth_mean = self.dfa_params['smooth_mean']
        
        x = rr_ms.astype(float)
        x = x[x > 0]
        ts = np.cumsum(x / 1000.0)
        ts = np.insert(ts, 0, 0.0)[:-1]
        starts = np.arange(0.0, ts[-1] - win_sec + 1e-9, step_sec)
        t_mid = starts + win_sec / 2.0
        
        def seg_alpha(seg):
            N = len(seg)
            if N < nmax * 3:
                return (np.nan, np.nan)
            y = np.cumsum(seg - np.mean(seg))
            ns = np.arange(nmin, nmax + 1, dtype=int)
            F = []
            for n in ns:
                Ns = N // n
                if Ns < 2:
                    F.append(np.nan)
                    continue
                Y = y[:Ns * n].reshape(Ns, n)
                t = np.arange(n, dtype=float)
                A = np.vstack([np.ones(n), t]).T
                ATA = np.linalg.inv(A.T @ A)
                AT = A.T
                sq = []
                for s in Y:
                    c = ATA @ (AT @ s)
                    resid = s - (A @ c)
                    sq.append(resid ** 2)
                F.append(np.sqrt(np.mean(np.concatenate(sq))))
            F = np.array(F, float)
            v = np.isfinite(F) & (F > 0)
            if v.sum() < 5:
                return (np.nan, np.nan)
            logn, logF = np.log10(ns[v]), np.log10(F[v])
            a0, a1 = polyfit(logn, logF, 1)
            yhat = a0 + a1 * logn
            r2 = 1 - (np.sum((logF - yhat) ** 2) / (np.sum((logF - np.mean(logF)) ** 2) + 1e-12))
            return float(a1), float(r2)
        
        a = []
        for s in starts:
            idx = np.where((ts >= s) & (ts < s + win_sec))[0]
            a1, r2 = seg_alpha(x[idx])
            if r2 < r2_min:
                a1 = np.nan
            a.append(a1)
        
        # Suavizado
        ser = pd.Series(a).interpolate(limit_direction='both')
        if smooth_med > 1:
            ser = ser.rolling(smooth_med, center=True, min_periods=1).median()
        if smooth_mean > 1:
            ser = ser.rolling(smooth_mean, center=True, min_periods=1).mean()
        
        return t_mid, ser.values
    
    def _filt_safe(self, sig, b, a):
        """Filtrado seguro con manejo de errores"""
        try:
            return filtfilt(b, a, sig, method='gust')
        except Exception:
            padlen = 3 * (max(len(a), len(b)) - 1)
            if len(sig) <= padlen:
                need = padlen - len(sig) + 1
                L = need // 2
                R = need - L
                seg = np.pad(sig, (L, R), mode='edge')
                out = filtfilt(b, a, seg, method='pad')
                return out[L:len(seg) - R]
            else:
                return filtfilt(b, a, sig, method='pad')
    
    def resp_spectral_classic(self, rr_ms, fs=4.0, band=None, win_sec=None, step_sec=None,
                             clamp=None, smooth_med=None, smooth_mean=None):
        """Análisis de respiración espectral clásico"""
        # Usar parámetros por defecto si no se especifican
        if band is None:
            band = tuple(self.resp_params['band_hz'])
        if win_sec is None:
            win_sec = self.resp_params['win_sec']
        if step_sec is None:
            step_sec = self.resp_params['step_sec']
        if clamp is None:
            clamp = tuple(self.resp_params['clamp_rpm'])
        if smooth_med is None:
            smooth_med = self.resp_params['smooth_med']
        if smooth_mean is None:
            smooth_mean = self.resp_params['smooth_mean']
        
        rr_s = rr_ms / 1000.0
        tb = np.cumsum(rr_s)
        tb = np.insert(tb, 0, 0.0)[:-1]
        t_u = np.arange(0.0, tb[-1] + 1e-9, 1.0 / fs)
        rr_u = np.interp(t_u, tb, rr_s)
        
        # Usar HR en lugar de RR para respiración
        sig = 60.0 / rr_u
        
        # Filtrado más conservador
        lo, hi = band
        nyq = fs / 2.0
        hi = min(hi, 0.45 * nyq)
        b, a = butter(2, [lo / nyq, hi / nyq], btype='band')
        sig = self._filt_safe(detrend(sig, type='linear'), b, a)
        
        n_win = int(round(win_sec * fs))
        n_step = int(round(step_sec * fs))
        starts = np.arange(0, len(sig) - n_win + 1, n_step, int)
        times = t_u[starts + n_win // 2]
        
        vals = []
        for s in starts:
            seg = sig[s:s + n_win]
            # PSD con ventana más suave
            f, P = welch(seg, fs=fs, nperseg=min(n_win, 256), noverlap=min(n_win, 256) // 4,
                        window='hann', detrend='constant')
            
            m = (f >= lo) & (f <= hi)
            if np.any(m):
                # Encontrar pico principal
                peak_idx = np.argmax(P[m])
                peak_freq = f[m][peak_idx]
                vals.append(peak_freq * 60.0)  # Hz -> rpm
            else:
                vals.append(np.nan)
        
        rpm = np.array(vals, float)
        rpm = pd.Series(rpm).interpolate(limit_direction='both').values
        rpm = np.clip(rpm, clamp[0], clamp[1])
        
        # Suavizado más ligero
        if smooth_med > 1:
            rpm = pd.Series(rpm).rolling(smooth_med, center=True, min_periods=1).median().values
        if smooth_mean > 1:
            rpm = pd.Series(rpm).rolling(smooth_mean, center=True, min_periods=1).mean().values
        
        return times, rpm
    
    def enhanced_quantile_map(self, pred, target, qs=(1, 5, 10, 25, 50, 75, 90, 95, 99)):
        """Mapeo por cuantiles mejorado"""
        m = np.isfinite(pred) & np.isfinite(target)
        if m.sum() < 50:
            return pred
        
        # Mapeo por cuantiles más fino
        q_pred = np.nanpercentile(pred[m], qs)
        q_tgt = np.nanpercentile(target[m], qs)
        
        # Extender rangos
        q_pred = np.r_[np.nanmin(pred[m]), q_pred, np.nanmax(pred[m])]
        q_tgt = np.r_[np.nanmin(target[m]), q_tgt, np.nanmax(target[m])]
        
        # Interpolación spline para suavidad
        f = interp1d(q_pred, q_tgt, kind='cubic', bounds_error=False, fill_value='extrapolate')
        mapped = f(pred)
        
        # Ajuste de escala final
        med_m = np.nanmedian(mapped[m])
        med_t = np.nanmedian(target[m])
        iqr_m = np.nanpercentile(mapped[m], 75.0) - np.nanpercentile(mapped[m], 25.0)
        iqr_t = np.nanpercentile(target[m], 75.0) - np.nanpercentile(target[m], 25.0)
        
        if iqr_m > 1e-6:
            mapped = med_t + (iqr_t / iqr_m) * (mapped - med_m)
            mapped = np.clip(mapped, np.nanmin(target[m]), np.nanmax(target[m]))
        
        return mapped
    
    def adaptive_calibration(self, pred, target):
        """Calibración adaptativa multi-método"""
        methods = []
        
        # Método 1: Quantile mapping básico
        try:
            cal1 = self.enhanced_quantile_map(pred, target)
            rmse1 = self.rmse_corr(cal1, target)[0]
            methods.append((cal1, rmse1, "quantile"))
        except:
            pass
        
        # Método 2: Transformación lineal robusta
        try:
            m = np.isfinite(pred) & np.isfinite(target)
            if m.sum() > 10:
                p_pred = np.nanpercentile(pred[m], [25, 50, 75])
                p_tgt = np.nanpercentile(target[m], [25, 50, 75])
                
                scale = (p_tgt[2] - p_tgt[0]) / (p_pred[2] - p_pred[0] + 1e-6)
                offset = p_tgt[1] - scale * p_pred[1]
                
                cal2 = scale * pred + offset
                cal2 = np.clip(cal2, np.nanmin(target[m]), np.nanmax(target[m]))
                rmse2 = self.rmse_corr(cal2, target)[0]
                methods.append((cal2, rmse2, "linear"))
        except:
            pass
        
        # Método 3: Mapeo por ventanas deslizantes
        try:
            cal3 = pred.copy()
            window = min(100, len(pred) // 10)
            for i in range(len(pred)):
                start = max(0, i - window // 2)
                end = min(len(pred), i + window // 2)
                
                p_win = pred[start:end]
                t_win = target[start:end]
                m_win = np.isfinite(p_win) & np.isfinite(t_win)
                
                if m_win.sum() > 5:
                    scale = np.nanstd(t_win[m_win]) / (np.nanstd(p_win[m_win]) + 1e-6)
                    offset = np.nanmean(t_win[m_win]) - scale * np.nanmean(p_win[m_win])
                    cal3[i] = scale * pred[i] + offset
            
            rmse3 = self.rmse_corr(cal3, target)[0]
            methods.append((cal3, rmse3, "sliding"))
        except:
            pass
        
        # Seleccionar mejor método
        if methods:
            best_cal, best_rmse, best_method = min(methods, key=lambda x: x[1])
            return best_cal
        else:
            return pred
    
    def rmse_corr(self, pred, tgt):
        """Calcula RMSE y correlación"""
        m = np.isfinite(pred) & np.isfinite(tgt)
        if m.sum() < 10:
            return float("inf"), 0.0
        rmse = float(np.sqrt(np.mean((pred[m] - tgt[m]) ** 2)))
        try:
            corr = float(np.corrcoef(pred[m], tgt[m])[0, 1])
            if np.isnan(corr):
                corr = 0.0
        except:
            corr = 0.0
        return rmse, corr
    
    def process_hrv_analysis(self, rr_file_content, csv_df=None, custom_params=None):
        """Función principal de procesamiento HRV"""
        # Actualizar parámetros si se proporcionan
        if custom_params:
            if 'dfa' in custom_params:
                self.dfa_params.update(custom_params['dfa'])
            if 'respiration' in custom_params:
                self.resp_params.update(custom_params['respiration'])
            if 'preprocessing' in custom_params:
                self.preprocessing_params.update(custom_params['preprocessing'])
        
        # Procesar intervalos RR
        rr = self.artifact_aggressive(self.read_rr_ms_from_text(rr_file_content))
        
        # Calcular frecuencia cardíaca
        t_hr, hr = self.hr_robust_1hz_from_rr(rr)
        
        # Calcular DFA α1
        t_dfa_opt, dfa_opt = self.dfa_alpha1_series_optimized(rr)
        dfa_rr_only = np.interp(t_hr, t_dfa_opt, dfa_opt)
        
        # Calcular respiración
        t_resp_opt, resp_opt = self.resp_spectral_classic(rr)
        resp_rr_only = np.interp(t_hr, t_resp_opt, resp_opt)
        
        results = {
            'success': True,
            'metadata': {
                'version': 'optimized_for_alphahrv',
                'total_duration_min': t_hr[-1] / 60.0,
                'rr_intervals_count': len(rr)
            },
            'time_series': {
                'time_s': t_hr,
                'hr_bpm': hr,
                'dfa_alpha1': dfa_rr_only,
                'respiration_rpm': resp_rr_only
            },
            'parameters': {
                'dfa': self.dfa_params.copy(),
                'respiration': self.resp_params.copy(),
                'preprocessing': self.preprocessing_params.copy()
            },
            'rr_intervals': rr
        }
        
        # Si hay datos de referencia, realizar comparación
        if csv_df is not None:
            try:
                tt, dfa_tgt, resp_tgt, hr_tgt = self.read_alpha_csv(csv_df)
                dfa_t1 = np.interp(t_hr, tt, dfa_tgt, left=np.nan, right=np.nan)
                resp_t1 = np.interp(t_hr, tt, resp_tgt, left=np.nan, right=np.nan)
                hr_t1 = np.interp(t_hr, tt, hr_tgt, left=np.nan, right=np.nan) if hr_tgt is not None else None
                
                # Alineado mejorado
                if hr_t1 is not None and np.isfinite(hr_t1).sum() > 50:
                    lag, rlag = self.best_lag_seconds_enhanced(hr_t1, hr, 30)
                    ref = "HR"
                else:
                    lag, rlag = self.best_lag_seconds_enhanced(dfa_t1, dfa_rr_only, 30)
                    ref = "DFA"
                
                # Aplicar lag principal
                hr_aligned = self.shift_series(hr, lag)
                dfa_aligned = self.shift_series(dfa_rr_only, lag)
                resp_aligned = self.shift_series(resp_rr_only, lag)
                
                # Micro-lags y calibración para DFA
                dfa_micro_lag, _ = self.best_lag_seconds_enhanced(dfa_t1, dfa_aligned, 15)
                dfa_final = self.shift_series(dfa_aligned, dfa_micro_lag)
                dfa_final = self.adaptive_calibration(dfa_final, dfa_t1)
                dfa_rmse, dfa_r = self.rmse_corr(dfa_final, dfa_t1)
                
                # Micro-lags y calibración para Respiración
                resp_micro_lag, _ = self.best_lag_seconds_enhanced(resp_t1, resp_aligned, 15)
                resp_final = self.shift_series(resp_aligned, resp_micro_lag)
                resp_final = self.adaptive_calibration(resp_final, resp_t1)
                resp_rmse, resp_r = self.rmse_corr(resp_final, resp_t1)
                
                # Agregar resultados de comparación
                results['comparison'] = {
                    'reference_data': {
                        'hr_target': hr_t1,
                        'dfa_target': dfa_t1,
                        'resp_target': resp_t1
                    },
                    'aligned_data': {
                        'hr_aligned': hr_aligned,
                        'dfa_final': dfa_final,
                        'resp_final': resp_final
                    },
                    'alignment': {
                        'main_lag_s': lag,
                        'dfa_microlag_s': dfa_micro_lag,
                        'resp_microlag_s': resp_micro_lag,
                        'reference_method': ref
                    },
                    'metrics': {
                        'dfa_correlation': dfa_r,
                        'dfa_rmse': dfa_rmse,
                        'resp_correlation': resp_r,
                        'resp_rmse': resp_rmse
                    }
                }
                
            except Exception as e:
                results['comparison_error'] = str(e)
        
        return results