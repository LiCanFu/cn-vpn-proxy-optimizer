import shutil
import subprocess
import unittest
from pathlib import Path


@unittest.skipUnless(shutil.which("ruby"), "需要 Ruby")
class RefreshTests(unittest.TestCase):
    def test_refresh_before_audit(self):
        subprocess.run(["ruby", "-r", "./scripts/refresh_and_verify.rb", "-e", """
require 'tempfile'
def controller(socket, method, path)
  $calls << method
  {'proxies'=>[{'name'=>'[P] new'}]}
end
def download(url)
  [{'name'=>$node}]
end
def system(*args)
  $calls << 'audit'
  raise unless JSON.parse(File.read(args.last))['proxies'].first['name']=='new'
  true
end
Tempfile.create do |f|
  f.write(JSON.generate('proxy-providers'=>{'P'=>{'type'=>'http','url'=>'test',
    'override'=>{'additional-prefix'=>'[P] '}}}))
  f.flush
  $calls=[]
  $node='old'
  begin
    run(f.path,'socket')
    abort 'accepted stale data'
  rescue RuntimeError
    raise unless $calls==['PUT','GET']
  end
  $node='new'
  run(f.path,'socket')
  abort unless $calls==['PUT','GET','PUT','GET','audit']
end
"""], cwd=Path(__file__).resolve().parents[1], check=True)


class MobileTests(unittest.TestCase):
    def test_fixed_primary_needs_distinct_backup(self):
        import json
        import tempfile
        from scripts.generate_shadowrocket_conf import generate_conf, load_audit_whitelists

        for names in (["fixed"], ["other"], ["fixed", "other"]):
            with self.subTest(names=names), tempfile.NamedTemporaryFile("w") as f:
                json.dump({"clean_nodes": [{"country": "US", "node": n} for n in names]}, f)
                f.flush()
                audit = load_audit_whitelists(f.name, "fixed")
                conf = generate_conf(preferred_region="US", preferred_primary_regex="fixed",
                                     audit_data=audit)
                self.assertEqual("美国备胎池" in conf, len(names) == 2)
                self.assertEqual("美国固定主力" in conf, len(names) == 2)
