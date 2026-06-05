import pandas as pd
from io import BytesIO

def export_to_excel(candidates: list, file_path: str = "resume_data.xlsx") -> None:
    """
    Export a list of candidate dicts to an Excel file.
    Appends to existing file if it exists.
    """
    new_df = pd.DataFrame(candidates)

    try:
        existing_df = pd.read_excel(file_path)
        combined_df = pd.concat([existing_df, new_df], ignore_index=True)
    except FileNotFoundError:
        combined_df = new_df

    combined_df.to_excel(file_path, index=False)
    print(f"Excel saved: {file_path} ({len(combined_df)} rows)")

def to_excel_bytes(df: pd.DataFrame) -> bytes:
    """Convert a DataFrame to Excel bytes for Streamlit download."""
    buffer = BytesIO()
    df.to_excel(buffer, index=False, engine="openpyxl")
    return buffer.getvalue()