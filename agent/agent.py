import pandas as pd
from google.adk import Workflow, Event, Agent
from typing import Any

# Definisikan daftar kolom yang diharapkan secara global untuk konsistensi
EXPECTED_COLUMNS = [
    "Invoice ID", "Date", "Branch", "Product Line", "Unit Price",
    "Quantity", "Total Payment", "Payment Method", "Customer Type", "Status/Notes"
]

# ==========================================
# 1. Definisikan Agent LLM
# ==========================================
business_analyst_agent = Agent(
    name="business_analyst",
    model="gemini-flash-latest", 
    instruction="""Anda adalah seorang analis data bisnis senior. Tugas Anda adalah 
    menerima ringkasan data transaksi bersih yang diberikan, lalu berikan kesimpulan 
    tren performa penjualan serta 3 rekomendasi bisnis strategis.""",
    output_schema=str,
)

def create_dataframe_with_expected_columns(data_list: list) -> pd.DataFrame:
    if not data_list:
        return pd.DataFrame(columns=EXPECTED_COLUMNS)
    else:
        return pd.DataFrame(data_list)

# ==========================================
# 2. Definisikan Nodes (Fungsi Python Pemroses Data)
# ==========================================

def read_and_validate_data(node_input: Any):
    """Node 1: Membaca dan Memvalidasi Data."""
    if isinstance(node_input, dict) and "data" in node_input:
        df = create_dataframe_with_expected_columns(node_input["data"])
    else:
        try:
            df = pd.read_csv("example-analytics.csv")
        except Exception as e:
            # Mencetak error secara eksplisit agar kita tahu jika ada kendala pembacaan
            print(f"[Sistem Log] Peringatan: Gagal membaca CSV. {e}")
            df = pd.DataFrame(columns=EXPECTED_COLUMNS) 

    # Deteksi nilai NULL, UNKNOWN, atau Anomali/Data Kotor
    has_null = df.isnull().values.any() or (df == "NULL").values.any()
    has_unknown = (df == "UNKNOWN").values.any()
    
    # Deteksi anomali secara eksplisit pada kolom Status/Notes
    has_anomaly = False
    if "Status/Notes" in df.columns:
        has_anomaly = df["Status/Notes"].astype(str).str.contains("Anomali|Kotor", case=False, na=False).any()
    
    is_clean = not (has_null or has_unknown or has_anomaly)
    
    status = "clean" if is_clean else "dirty"
    return {"data": df.to_dict(orient="records"), "status": status}


def data_imputation(node_input: Any):
    """Node 2: Pembersihan Data Kotor."""
    df = create_dataframe_with_expected_columns(node_input.get("data", []))
    
    # Gunakan None (primitif Python) alih-alih pd.NA untuk keamanan serialisasi payload ADK
    df = df.replace("NULL", None)
    
    if "Date" in df.columns:
        df["Date"] = df["Date"].ffill().bfill() 
        
    if "Product Line" in df.columns:
        df["Product Line"] = df["Product Line"].replace("UNKNOWN", "Lainnya")
        
    # Perbaikan Kalkulasi Finansial untuk Anomali
    if all(col in df.columns for col in ["Unit Price", "Quantity", "Total Payment", "Status/Notes"]):
        df["Unit Price"] = pd.to_numeric(df["Unit Price"], errors="coerce")
        df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce")
        
        anomaly_mask = df["Status/Notes"].astype(str).str.contains("Anomali", case=False, na=False)
        if anomaly_mask.any():
            df.loc[anomaly_mask, "Total Payment"] = df.loc[anomaly_mask, "Unit Price"] * df.loc[anomaly_mask, "Quantity"]
            
        df["Status/Notes"] = "Normal"
        
    # Pastikan sisa NaN/NaT diubah menjadi None sebelum dilempar kembali sebagai dict
    df = df.where(pd.notnull(df), None)
    
    return {"data": df.to_dict(orient="records")}


def prepare_analysis_input(node_input: Any):
    """Node 3: Mengolah DataFrame menjadi ringkasan teks untuk LLM."""    
    df = create_dataframe_with_expected_columns(node_input.get("data", []))

    if "Total Payment" in df.columns and df["Total Payment"].dtype == object:
        df["Total Payment"] = df["Total Payment"].astype(str).str.replace(r'[\$,]', '', regex=True)

    df["Total Payment"] = pd.to_numeric(df["Total Payment"], errors='coerce')
    
    if not df.empty and "Branch" in df.columns and "Total Payment" in df.columns:
        trend_df = df.dropna(subset=["Total Payment"])
        trend = trend_df.groupby("Branch")["Total Payment"].sum().to_dict() if not trend_df.empty else {}
    else:
        trend = {} 

    summary_text = "Berikut adalah ringkasan total pendapatan penjualan per cabang dari data transaksi yang terverifikasi bersih:\n"
    if trend:
        for branch, total in trend.items():
            summary_text += f"- {branch}: ${total:.2f}\n"
    else:
        summary_text += "Tidak ada data pendapatan yang tersedia untuk analisis."
    return summary_text


# ==========================================
# 3. Definisikan Fungsi Router
# ==========================================

def router(node_input: Any):
    route_value = node_input.get("status", "clean")
    return Event(route=route_value, output=node_input)


# ==========================================
# 4. Definisikan ADK Workflow
# ==========================================

root_agent = Workflow(
    name="data_cleaning_and_ai_analysis_workflow",
    edges=[
        ("START", read_and_validate_data),
        (read_and_validate_data, router),
        (router, {
            "clean": prepare_analysis_input,
            "dirty": data_imputation
        }),
        (data_imputation, read_and_validate_data),
        (prepare_analysis_input, business_analyst_agent)
    ]
)