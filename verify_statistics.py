from pathlib import Path
import hashlib
p=Path(__file__).resolve().parent
for name in ["S7_A_층화_정밀도.csv","S7_B_표집반영_지표.csv"]:
 a=(p/"expected"/name).read_bytes();b=(p/"recomputed"/name).read_bytes()
 assert a==b,name
 print(name,"byte-identical",hashlib.sha256(b).hexdigest())
