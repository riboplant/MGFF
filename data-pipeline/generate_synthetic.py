"""
Generates synthetic financial flows data and writes Parquet files
to backend/data/processed/.
"""
import os
import numpy as np
import pandas as pd
from pathlib import Path

OUTPUT_DIR = Path(__file__).parent.parent / "backend" / "data" / "processed"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

COUNTRIES = [
    ("USA","United States","Estados Unidos","North America",38.9,-77.0,"🇺🇸"),
    ("CHN","China","China","East Asia",39.9,116.4,"🇨🇳"),
    ("DEU","Germany","Alemania","Europe",52.5,13.4,"🇩🇪"),
    ("GBR","United Kingdom","Reino Unido","Europe",51.5,-0.1,"🇬🇧"),
    ("JPN","Japan","Japón","East Asia",35.7,139.7,"🇯🇵"),
    ("FRA","France","Francia","Europe",48.9,2.3,"🇫🇷"),
    ("CAN","Canada","Canadá","North America",45.4,-75.7,"🇨🇦"),
    ("AUS","Australia","Australia","Oceania",-35.3,149.1,"🇦🇺"),
    ("BRA","Brazil","Brasil","South America",-15.8,-47.9,"🇧🇷"),
    ("IND","India","India","South Asia",28.6,77.2,"🇮🇳"),
    ("KOR","South Korea","Corea del Sur","East Asia",37.6,127.0,"🇰🇷"),
    ("NLD","Netherlands","Países Bajos","Europe",52.4,4.9,"🇳🇱"),
    ("ESP","Spain","España","Europe",40.4,-3.7,"🇪🇸"),
    ("CHE","Switzerland","Suiza","Europe",46.9,7.4,"🇨🇭"),
    ("SGP","Singapore","Singapur","Southeast Asia",1.3,103.8,"🇸🇬"),
    ("RUS","Russia","Rusia","Europe",55.8,37.6,"🇷🇺"),
    ("MEX","Mexico","México","Latin America",19.4,-99.1,"🇲🇽"),
    ("SAU","Saudi Arabia","Arabia Saudita","Middle East",24.7,46.7,"🇸🇦"),
    ("ZAF","South Africa","Sudáfrica","Africa",-25.7,28.2,"🇿🇦"),
    ("NGA","Nigeria","Nigeria","Africa",9.1,7.5,"🇳🇬"),
    ("ARG","Argentina","Argentina","South America",-34.6,-58.4,"🇦🇷"),
    ("CHL","Chile","Chile","South America",-33.5,-70.6,"🇨🇱"),
    ("COL","Colombia","Colombia","South America",4.7,-74.1,"🇨🇴"),
    ("IDN","Indonesia","Indonesia","Southeast Asia",-6.2,106.8,"🇮🇩"),
    ("TUR","Turkey","Turquía","Europe",39.9,32.9,"🇹🇷"),
    ("POL","Poland","Polonia","Europe",52.2,21.0,"🇵🇱"),
    ("SWE","Sweden","Suecia","Europe",59.3,18.1,"🇸🇪"),
    ("ARE","UAE","Emiratos Árabes","Middle East",24.5,54.4,"🇦🇪"),
    ("EGY","Egypt","Egipto","Africa",30.1,31.2,"🇪🇬"),
    ("VNM","Vietnam","Vietnam","Southeast Asia",21.0,105.8,"🇻🇳"),
]

# (source, target, base_value_millions, flow_type)
CORRIDORS = [
    ("USA","GBR",8000,"FDI"), ("USA","CAN",12000,"FDI"), ("USA","DEU",5000,"FDI"),
    ("USA","JPN",4000,"FDI"), ("USA","NLD",6000,"FDI"), ("USA","CHN",3000,"FDI"),
    ("USA","AUS",2500,"FDI"), ("USA","FRA",3500,"FDI"), ("USA","CHE",4500,"FDI"),
    ("USA","SGP",2000,"FDI"), ("USA","BRA",2000,"FDI"), ("USA","MEX",3000,"FDI"),
    ("CHN","USA",1500,"FDI"), ("CHN","BRA",1800,"FDI"), ("CHN","ARG",800,"FDI"),
    ("CHN","ZAF",600,"FDI"), ("CHN","NGA",500,"FDI"), ("CHN","AUS",1200,"FDI"),
    ("CHN","EGY",700,"FDI"), ("CHN","VNM",900,"FDI"), ("CHN","IDN",1100,"FDI"),
    ("DEU","USA",6000,"FDI"), ("DEU","GBR",3000,"FDI"), ("DEU","FRA",2500,"FDI"),
    ("DEU","POL",1800,"FDI"), ("DEU","CHN",2200,"FDI"), ("DEU","ESP",1500,"FDI"),
    ("GBR","USA",7000,"FDI"), ("GBR","DEU",2800,"FDI"), ("GBR","NLD",3200,"FDI"),
    ("GBR","IND",1500,"FDI"), ("GBR","AUS",2000,"FDI"), ("GBR","SGP",1200,"FDI"),
    ("JPN","USA",5000,"FDI"), ("JPN","CHN",2000,"FDI"), ("JPN","AUS",1500,"FDI"),
    ("JPN","IND",1200,"FDI"), ("JPN","VNM",1800,"FDI"), ("JPN","IDN",1400,"FDI"),
    ("NLD","USA",5500,"FDI"), ("NLD","DEU",2000,"FDI"), ("NLD","GBR",3000,"FDI"),
    ("SGP","IND",2000,"FDI"), ("SGP","IDN",1200,"FDI"), ("SGP","VNM",800,"FDI"),
    ("SAU","USA",1500,"FDI"), ("SAU","EGY",600,"FDI"), ("SAU","ARE",800,"FDI"),
    ("AUS","USA",2200,"FDI"), ("AUS","GBR",1800,"FDI"), ("BRA","ARG",500,"FDI"),
]

rng = np.random.default_rng(42)

def generate_flows():
    rows = []
    for i, (src, tgt, base, ftype) in enumerate(CORRIDORS):
        for year in range(2000, 2024):
            year_factor = 1 + (year - 2000) * 0.04
            noise = 0.7 + rng.random() * 0.6
            value = max(10.0, round(base * year_factor * noise, 1))
            rows.append({
                "flow_id": f"f{i}_{year}",
                "source_country": src,
                "target_country": tgt,
                "year": year,
                "value_usd": value,
                "flow_type": ftype,
            })
    return pd.DataFrame(rows)

def generate_countries():
    return pd.DataFrame(
        COUNTRIES,
        columns=["iso3", "name", "name_es", "region", "lat", "lon", "flag_emoji"],
    )

if __name__ == "__main__":
    flows_df = generate_flows()
    countries_df = generate_countries()

    flows_path = OUTPUT_DIR / "flows.parquet"
    countries_path = OUTPUT_DIR / "countries.parquet"

    flows_df.to_parquet(flows_path, index=False)
    countries_df.to_parquet(countries_path, index=False)

    print(f"✓ flows.parquet: {len(flows_df)} rows → {flows_path}")
    print(f"✓ countries.parquet: {len(countries_df)} rows → {countries_path}")
