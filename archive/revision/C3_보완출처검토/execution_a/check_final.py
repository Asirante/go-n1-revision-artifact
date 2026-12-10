import pathlib,subprocess
b=pathlib.Path(__file__).resolve().parent
for i,pat in {1:r'UserConfigFields|registerUserConfig|plugin.Register|func Register\(',22:r'userAliases|aliasSrvc.GetByUser|aliasService.GetByUser',58:r'migrations\s*=|migrations\[|append\(migrations|addRecoverPermission'}.items():
 subprocess.run(['python3',str(b/'search_source.py'),f'C3-{i:03d}',pat],check=True)
