import pathlib,subprocess
b=pathlib.Path(__file__).resolve().parent
jobs={1:r'func .*Translate|func .*UserConfigFields',4:r'\.Middleware\(|NewRouter|\.Register\(',7:r'dbfsOption\) apply|func.*dbfsOption|WithRequiredCapabilities',10:r'source/system|source/example|RegisterInit\(|initializers\s*=|InitData\(',22:r'\.DeleteMulti\(|func .*DeleteMulti',25:r'func.*liteDB|funcs\.\.\.|liteDbImpl',37:r'SearchUserTopList|func.*Search\(|PageSize|Limit\(',40:r'\.Role\s*=|Role:|func .*CreateUser|func .*UpdateUser',46:r'"smtp"|initSMTPMessengers|func .*Settings|reload',52:r'limit|Limit|NewPagedSqlCnd',64:r'func .*GetLdapGroups|SearchRequest|SizeLimit|SearchWithPaging',67:r'func responseOk|Challenge|challenge',61:r'health\.Register|extra\s*='}
for i,p in jobs.items():
 print('\n### C3-%03d'%i,flush=True);subprocess.run(['python3',str(b/'search_source.py'),f'C3-{i:03d}',p],check=True,stdout=subprocess.DEVNULL)
print('saved refined production searches; inspect per-packet JSON')
