"""Small closed, trusted source sets with integral elaborated parameters."""
from hashlib import sha256
from pathlib import Path

from rtlprep.native_ledger import require
from rtlprep.representation import digest


def elaborate(files, top):
    from pyslang import ast, syntax, SVInt

    compilation = ast.Compilation()
    for name, buf in sorted(files.items()):
        require(Path(name).name == name and b"`include" not in buf, "closed source set")
        compilation.addSyntaxTree(syntax.SyntaxTree.fromText(buf.decode(), name))
    roots = [s for s in compilation.getRoot().topInstances if s.name == top]
    require(len(roots) == 1 and not len(compilation.getAllDiagnostics()), "elaboration")
    manager = compilation.sourceManager
    rows = {}

    def site(loc):
        return [str(manager.getFileName(loc)), manager.getLineNumber(loc), manager.getColumnNumber(loc) or None]

    def visit(s):
        if not isinstance(s, ast.InstanceSymbol):
            return
        path = s.hierarchicalPath
        require(path not in rows, "instance collision")
        params = {}
        for p in s.body.parameters:
            if p.isLocalParam:
                continue
            require(isinstance(p, ast.ParameterSymbol) and isinstance(p.value.value, SVInt)
                    and not p.value.value.hasUnknown, "unsupported parameter")
            params[p.name] = dict(value=int(p.value.value), width=p.value.value.bitWidth,
                                  signed=p.value.value.isSigned, declaration=site(p.location))
        rows[path] = dict(module=s.definition.name, site=site(s.location), parameters=params)

    roots[0].visit(visit)
    checksums = {k: sha256(v).hexdigest() for k, v in files.items()}
    return dict(top=top, files=checksums, snapshot=digest([top, checksums, rows]), instances=rows)
