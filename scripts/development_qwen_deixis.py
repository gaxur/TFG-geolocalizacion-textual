"""Añade referencias de orientación al perfil de texto aislado antes de su sellado."""


def bind(mirror, replace):
    path = mirror / 'src/tfg_phase0/qwen_literal_preservation.py'
    # El perfil de desarrollo v5 incorpora ya la perspectiva del v4.
    source = path.read_text()
    if any(f'VERSION = "qwen-literal-preservation-dev-{version}"' in source for version in ("v5", "v6", "v7")):
        if ('"in front of me", "deictic"' not in source or 'if h["role"] in ' not in source
                or '"deictic", "numeral"' not in source):
            raise ValueError("El perfil literal carece del cotejo de perspectiva")
        return
    source = replace(source, 'qwen-literal-preservation-dev-v3',
                     'qwen-literal-preservation-dev-v4')
    # «El edificio de enfrente» refiere al observador. «Enfrente de la fuente»
    # tiene un ancla explícita y no puede recibir la misma pista.
    source = replace(source, '_TERMS = (', r'''_TERMS = (
    (r"de enfrente(?! (?:de |del ))", r"in front of me|opposite me|across from me",
     "in front of me", "deictic"),''')
    roles = '{"specificity", "finish", "width", "shape", "size"}'
    for operator in (' in ', ' not in '):
        anchor = 'h["role"]' + operator
        source = replace(source, anchor + roles, anchor + roles[:-1] + ', "deictic"}')
    anchor = '    operators = {"ahead",'
    source = replace(source, anchor, r'''    elif lang == "en":
        text = re.sub(r"^in front,? (?=there (?:is|are)\b)", "In front of me ", text, flags=re.I)
''' + anchor)
    compile(source, str(path), 'exec')
    path.write_text(source)
