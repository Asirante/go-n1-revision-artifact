import pathlib,subprocess,sys
b=pathlib.Path(__file__).resolve().parent
for job in sys.argv[1:]:subprocess.run(['python3',str(b/'run_job.py'),job],check=True)
