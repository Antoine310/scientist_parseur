from pathlib import Path
import hashlib
import urllib.request

URL='https://raw.githubusercontent.com/openhwfoundation/cva6/742dc82a0c706e0a3bfb98b709fd3ee06d50d12a/'
FILES={'core/include/config_pkg.sv': 'f6f193daa7dfe1161689f651d6aa6e2b1fdec6560fc83c1313385e944ce4c97c',
       'core/include/cv64a6_imafdc_sv39_config_pkg.sv': '5d0ca10eac2368a5c1276f8b6a893d699bc37a89d3d197d9c439a0ef7a228e8f',
       'core/include/build_config_pkg.sv': '15dcfdd9b8e0c14ffb4ebb04aa85f259dac607b5816233dbdf9ff2e1b52cc2bc',
       'core/include/riscv_pkg.sv': '225881e0df4c08d0d9768999408c7c93186a59270955a391bccd63f34b95777a',
       'core/include/ariane_pkg.sv': 'f492b1dda7044c4d202df1a1e4609a53fbecc94ad3f08b5d6d9a150b4569d2d7',
       'core/decoder.sv': 'cd419137a624bb73cfc800e14d1852f65b603b7a8a64bd5c0e9617a5c7db422a',
       'core/commit_stage.sv': '7bb90c8f04dd669a2df888ad8dfabcf924815c88ed7a67a18eda3fb2a2361f7a',
       'core/cva6.sv': '87d864b5b2095c6803b910f87b0d1b9537d0e2cac4dde9f7fa2f6d048791fc1d'}
if __name__=='__main__':
    for name,digest in FILES.items():
        with urllib.request.urlopen(URL+name,timeout=45) as r:
            data=r.read()
        if hashlib.sha256(data).hexdigest()!=digest:raise ValueError(name)
        Path(Path(name).name).write_bytes(data)
