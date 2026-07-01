"""
极简数据获取模块
测试：本地pkl + akshare 两个数据源
"""
import pandas as pd
import os

# ========== 本地pkl目录 ==========
LOCAL_PKL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "ETF", "1d")


def _extract_code_suffix(code: str) -> tuple:
    """从sh510300提取510300和SH"""
    code = code.strip().lower()
    if code.startswith('sh'):
        return code[2:], 'SH'
    elif code.startswith('sz'):
        return code[2:], 'SZ'
    elif code.startswith('hk'):
        return code[2:], 'HK'
    elif code.startswith('us'):
        return code[2:], 'US'
    elif code.isdigit():
        if code.startswith(('51', '56', '58', '59', '60')):
            return code, 'SH'
        return code, 'SZ'
    return None, None


def _fetch_local_pkl(code: str, start_date: str, end_date: str) -> pd.DataFrame:
    """从本地pkl读取K线数据"""
    pure_code, suffix = _extract_code_suffix(code)
    if not pure_code:
        return pd.DataFrame()
    
    fname = f"{pure_code}_{suffix}_1d.pkl"
    pkl_path = os.path.join(LOCAL_PKL_DIR, fname)
    
    if not os.path.exists(pkl_path):
        return pd.DataFrame()
    
    try:
        df = pd.read_pickle(pkl_path)
        df = df.reset_index()
        df.columns = [c.lower() for c in df.columns]
        
        if 'stime' in df.columns:
            df['date'] = pd.to_datetime(df['stime'].astype(str), format='%Y%m%d').dt.strftime('%Y-%m-%d')
        elif 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date']).dt.strftime('%Y-%m-%d')
        
        for col in ['open', 'high', 'low', 'close', 'volume']:
            if col not in df.columns:
                return pd.DataFrame()
        
        df = df[(df['close'] > 0) & (df['open'] > 0)]
        df = df[['date', 'open', 'high', 'low', 'close', 'volume']].sort_values('date').reset_index(drop=True)
        df['amount'] = df['volume'] * df['close']
        
        # 按日期范围筛选
        df = df[(df['date'] >= start_date) & (df['date'] <= end_date)]
        return df
    except Exception:
        return pd.DataFrame()


def _fetch_akshare(code: str, start_date: str, end_date: str) -> pd.DataFrame:
    """使用AKShare获取ETF K线数据"""
    try:
        import akshare as ak
    except ImportError:
        return pd.DataFrame()
    
    # 去掉 sh/sz 前缀
    pure_code = code[2:] if code[:2].lower() in ('sh', 'sz') else code
    
    try:
        df = ak.fund_etf_hist_em(
            symbol=pure_code,
            period="daily",
            start_date=start_date.replace("-", ""),
            end_date=end_date.replace("-", ""),
            adjust="qfq"
        )
        if df.empty:
            return pd.DataFrame()
        
        df.columns = [c.lower() for c in df.columns]
        df = df.rename(columns={
            '日期': 'date', '开盘': 'open', '最高': 'high',
            '最低': 'low', '收盘': 'close', '成交量': 'volume'
        })
        df['date'] = pd.to_datetime(df['date']).dt.strftime('%Y-%m-%d')
        df = df[['date', 'open', 'high', 'low', 'close', 'volume']].sort_values('date').reset_index(drop=True)
        df['amount'] = df['volume'] * df['close']
        return df
    except Exception as e:
        print(f"akshare error: {e}")
        return pd.DataFrame()


def _fetch_akshare_tx(code: str, start_date: str, end_date: str) -> pd.DataFrame:
    """使用AKShare腾讯数据源获取ETF K线数据"""
    try:
        import akshare as ak
    except ImportError:
        return pd.DataFrame()
    
    # 去掉 sh/sz 前缀
    pure_code = code[2:] if code[:2].lower() in ('sh', 'sz') else code
    
    try:
        df = ak.stock_zh_a_hist_tx(
            symbol=pure_code,
            period="daily",
            start_date=start_date.replace("-", ""),
            end_date=end_date.replace("-", ""),
            adjust="qfq"
        )
        if df.empty:
            return pd.DataFrame()
        
        df.columns = [c.lower() for c in df.columns]
        df = df.rename(columns={
            '日期': 'date', '开盘': 'open', '最高': 'high',
            '最低': 'low', '收盘': 'close', '成交量': 'volume'
        })
        df['date'] = pd.to_datetime(df['date']).dt.strftime('%Y-%m-%d')
        df = df[['date', 'open', 'high', 'low', 'close', 'volume']].sort_values('date').reset_index(drop=True)
        df['amount'] = df['volume'] * df['close']
        return df
    except Exception as e:
        print(f"akshare_tx error: {e}")
        return pd.DataFrame()


def fetch_data(code: str, start_date: str, end_date: str, source: str = "auto") -> dict:
    """
    获取数据，返回字典包含结果和状态
    source: "local" | "akshare" | "akshare_tx" | "auto"
    """
    result = {"source": source, "code": code, "rows": 0, "df": pd.DataFrame(), "error": None}
    
    if source in ("auto", "local"):
        df = _fetch_local_pkl(code, start_date, end_date)
        if not df.empty:
            result["source"] = "local"
            result["df"] = df
            result["rows"] = len(df)
            return result
    
    if source in ("auto", "akshare"):
        df = _fetch_akshare(code, start_date, end_date)
        if not df.empty:
            result["source"] = "akshare"
            result["df"] = df
            result["rows"] = len(df)
            return result
    
    if source in ("auto", "akshare_tx"):
        df = _fetch_akshare_tx(code, start_date, end_date)
        if not df.empty:
            result["source"] = "akshare_tx"
            result["df"] = df
            result["rows"] = len(df)
            return result
    
    result["error"] = "无数据"
    return result
