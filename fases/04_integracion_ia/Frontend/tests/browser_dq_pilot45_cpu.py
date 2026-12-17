"""Firefox CPU: python -m fases.04_integracion_ia.Frontend.tests.browser_dq_pilot45_cpu [--supervised | --supervised-visual | --historical ROOT]."""

from importlib import import_module
import argparse
import json
import os
import socket
from contextlib import ExitStack
from pathlib import Path
from subprocess import DEVNULL, Popen
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic, sleep

import httpx
import uvicorn

_fixture_dq_pilot45_session_flow = import_module("fases.05_experimentos.DialogueVPR.tests.test_dq_pilot45_session_flow")
fixture_app = _fixture_dq_pilot45_session_flow.fixture_app
supervised_cpu = import_module("fases.04_integracion_ia.Backend.tests.test_dq_pilot46_supervised_sessions")
historical_cpu = import_module("fases.05_experimentos.DialogueVPR.tests.test_dq_pilot51_historical_replay")
visual_cpu = import_module("fases.05_experimentos.DialogueVPR.tests.test_dq_pilot52_supervised_visual")


def port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def wait(check):
    until = monotonic() + 18
    while monotonic() < until:
        try:
            if result := check():
                return result
        except httpx.TransportError:
            pass
        sleep(0.10)
    raise AssertionError(f"Tiempo de espera agotado: {check}")


def stop(process):
    process.terminate()
    process.wait(timeout=10)


def main(*, supervised=False, historical=None, supervised_visual=False):
    with ExitStack() as stack:
        tmp = Path(stack.enter_context(TemporaryDirectory(prefix="dq45-browser-")))
        if historical:
            app = historical_cpu.replay_app(tmp, historical)[0]
        else:
            app = supervised_cpu.fixture_app(tmp)[0] if supervised or supervised_visual else fixture_app(tmp, panel_delay=2.0)[0]
        api_port, ui_port, driver_port = port(), port(), port()
        server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=api_port, log_level="error"))
        thread = Thread(target=server.run, daemon=True)
        thread.start()
        stack.callback(thread.join, 5)
        stack.callback(setattr, server, "should_exit", True)
        ui = f"http://127.0.0.1:{ui_port}"
        driver = f"http://127.0.0.1:{driver_port}"
        vite = Popen(["node", "node_modules/vite/bin/vite.js", "--port", str(ui_port), "--strictPort"], cwd="frontend", env={**os.environ, "VITE_ATLAS_UI_MODE": "app", "VITE_PROXY_TARGET": f"http://127.0.0.1:{api_port}", "MVP_MAP_ASSETS_DIR": str(tmp / "no-map-assets")}, stdout=DEVNULL)
        stack.callback(stop, vite)
        gecko = Popen(["geckodriver", "--port", str(driver_port)], stdout=DEVNULL)
        stack.callback(stop, gecko)
        client = stack.enter_context(httpx.Client(timeout=25, trust_env=False))
        wait(lambda: client.get(f"{driver}/status").is_success and client.get(f"{ui}/").is_success)
        started = client.post(f"{driver}/session", json={"capabilities": {"alwaysMatch": {"browserName": "firefox", "moz:firefoxOptions": {"args": ["-headless"], "prefs": {"webgl.disabled": True, "layers.acceleration.disabled": True, "gfx.webrender.software": True}}}}})
        assert started.is_success, started.text
        path = f"{driver}/session/{started.json()['value']['sessionId']}"
        stack.callback(client.delete, path)

        def command(endpoint, **data):
            response = client.post(f"{path}/{endpoint}", json=data)
            assert response.is_success, response.text
            return response.json()["value"]

        def js(script, *args):
            return command("execute/sync", script=script, args=list(args))

        def until(script):
            try:
                return wait(lambda: js(f"return Boolean({script});"))
            except AssertionError as exc:
                raise AssertionError(f"Navegador no confirmó: {script}\n{js('return document.body.innerText;')}") from exc

        def fill(selector, text):
            js("const input=document.querySelector(arguments[0]);input.value=arguments[1];input.dispatchEvent(new Event('input',{bubbles:true}));", selector, text)

        def click(selector):
            js("document.querySelector(arguments[0]).click();", selector)

        command("url", url=ui)
        if supervised_visual:
            until("document.querySelector('#search-form button')?.textContent.includes('Preparar sesión para autorización')")
            fill('#description', supervised_cpu.DESCRIPTION)
            click('#search-form button')
            until("document.body.textContent.includes('espera autorización Qwen E0')")
            session_file = next((tmp/'sessions').glob('dq-iterative-*/session.json'))
            prepared = json.loads(session_file.read_text())
            sid = prepared['session_id']
            native_api = stack.enter_context(httpx.Client(base_url=f'http://127.0.0.1:{api_port}',timeout=15,trust_env=False))
            registration = supervised_cpu.registration_for(prepared)
            registration.update(dq_pilot=dict(configuration_sha256='d'*64,policy_sha256='e'*64),
                                qwen_translation=dict(configuration_sha256='f'*64,policy_sha256='9'*64))
            supervised_cpu.sessions.atomic(tmp/'inbox'/'registrations'/f'{sid}.json',registration)
            supervised_cpu.register(native_api,sid)
            replies=['Veo un reloj.', 'Veo también un arco.', 'Hay una torre.']
            for index in range(4):
                stage=f'E{index}'
                visual_cpu.retrieve(native_api,tmp,sid,stage)
                until("document.querySelectorAll('.map-result-marker').length===10")
                if index==3:
                    until("document.querySelector('.map-primary-actions')?.textContent.includes('RANKING E3')")
                    break
                visual_cpu.receive_panel(native_api,tmp,sid,stage)
                until("document.querySelector('[data-kind=panel][data-approved=true]')")
                until("Array.from(document.querySelectorAll('.dq-evidence-grid img')).filter(x=>x.complete&&x.naturalWidth>0).length===4")
                assert js("return document.querySelector('.dq-replay-evidence').textContent.includes('fixture CPU') && !document.querySelector('#freetext-answer-form');")
                fill('#dq-visual-declaration', visual_cpu.DECLARATION)
                click('[data-kind=panel][data-approved=true]')
                until("document.body.textContent.includes('Solicitud oficial DQ-Pilot preparada')")
                operation=supervised_cpu.expected(native_api,sid)
                assert operation['stage']==stage and operation['component']=='dq_pilot'
                visual_cpu.consume(native_api,tmp,sid,visual_cpu.visual_terminal(operation))
                until("document.querySelector('[data-kind=question][data-approved=true]')")
                assert js("return document.querySelector('.dq-replay-evidence').textContent.includes('no salida del modelo');")
                js("document.querySelectorAll('[data-dq-check]').forEach(x=>x.checked=true);")
                fill('#dq-visual-declaration',visual_cpu.DECLARATION)
                click('[data-kind=question][data-approved=true]')
                until("document.querySelector('#visual-translation-author')")
                fill('#visual-translation-author',visual_cpu.AUTHOR)
                fill('#visual-translation-text',visual_cpu.fixture_es(index))
                click('[data-action=save-supervised-translation]')
                until("document.querySelector('.pilot-translation-review')?.textContent.includes('no Qwen') && !document.querySelector('#freetext-answer-form')")
                if index==1:
                    command('refresh')
                    until("document.querySelector('.pilot-translation-review')?.textContent.includes('Traducción ES')")
                fill('#pilot-translation-declaration',visual_cpu.DECLARATION)
                click('[data-pilot-translation=accept_for_this_technical_pilot]')
                until("document.querySelector('[data-action=open-dialogue]') && !document.querySelector('.pilot-translation-review')")
                click('[data-action=open-dialogue]')
                until("document.querySelector('#freetext-answer-form')")
                fill('#freetext-answer',replies[index])
                click('#freetext-answer-form button[type=submit]')
                wait(lambda: (next_op:=native_api.get(visual_cpu.private(sid)+'/expected')).is_success and next_op.json()['stage']==f'E{index+1}')
            command('refresh')
            until("document.querySelector('.map-primary-actions')?.textContent.includes('RANKING E3') && document.querySelectorAll('.map-result-marker').length===10")
            click('[data-action=open-dialogue]')
            until("document.querySelector('#dialogue-modal[open] .status-completed')")
            assert js("return arguments[0].every(text=>document.querySelector('.freetext-accumulated').textContent.includes(text)) && !document.querySelector('#freetext-answer-form');",replies)
            assert visual_cpu.get(native_api,sid)['description_es']==supervised_cpu.DESCRIPTION
            print('DQ_PILOT52_BROWSER_SUPERVISED_E0_E3_CPU_PASS (fixtures explícitos, SSE vivo, revisión, E3 y recarga; WebGL deshabilitado)')
            return
        if historical:
            until("document.querySelector('[data-action=open-historical-replay]')")
            click('[data-action="open-historical-replay"]')
            until("document.querySelectorAll('.map-result-marker').length===10 && document.querySelector('.dq-replay-evidence')")
            until("Array.from(document.querySelectorAll('.dq-evidence-grid img')).filter(img=>img.complete&&img.naturalWidth>0).length===4")
            assert js("return document.querySelector('.dq-replay-evidence').textContent.includes(arguments[0]);", historical_cpu.EN)
            assert js("return document.querySelector('.dq-evidence-grid').textContent.includes('Puesto 12') && !document.querySelector('#freetext-answer-form');")
            ranking = js("return [...document.querySelectorAll('.map-result-marker')].map(marker=>marker.getAttribute('aria-label'));")
            fill('#historical-translation-es', historical_cpu.ES)
            click('[data-action="save-historical-translation"]')
            until("document.querySelector('.pilot-translation-review')?.textContent.includes('no Qwen')")
            command('refresh')
            until("document.querySelector('.pilot-translation-review') && !document.querySelector('#freetext-answer-form')")
            assert js("return [arguments[0],arguments[1]].every(s=>document.querySelector('.pilot-translation-review').textContent.includes(s));", historical_cpu.EN, historical_cpu.ES)
            fill('#pilot-translation-declaration', 'Fixture CPU de navegador: no es una decisión del operador.')
            click('[data-pilot-translation="accept_for_this_technical_pilot"]')
            until("document.querySelector('[data-action=open-dialogue]')")
            click('[data-action="open-dialogue"]')
            until("document.querySelector('#freetext-answer-form') && document.querySelector('.dq-replay-evidence').textContent.includes('Decisión humana registrada')")
            fill('#freetext-answer', historical_cpu.REPLY)
            click('#freetext-answer-form button[type="submit"]')
            session_file = next((tmp / 'sessions').glob('dq-iterative-*/session.json'))
            session = wait(lambda: (s if (s := json.loads(session_file.read_text()))['status']=='completed' else None))
            command('refresh')
            until("document.querySelectorAll('.map-result-marker').length===10 && document.querySelector('[data-action=open-dialogue]')")
            assert js("return JSON.stringify([...document.querySelectorAll('.map-result-marker')].map(marker=>marker.getAttribute('aria-label')))===JSON.stringify(arguments[0]);", ranking)
            assert js("return document.querySelector('.map-primary-actions').textContent.includes('REPRODUCCIÓN HISTÓRICA');")
            click('[data-action="open-dialogue"]')
            until("document.querySelector('.session-outcome')?.textContent.includes('No se ejecutaron modelos')")
            assert js("return document.querySelector('.freetext-chat').textContent.includes(arguments[0]) && !document.querySelector('#freetext-answer-form');", historical_cpu.REPLY)
            event_url = f"{historical_cpu.PUBLIC}/sessions/{session['session_id']}/events/stream"
            stream = command('execute/async', script="fetch(arguments[0],{headers:{'Last-Event-ID':'4'}}).then(r=>r.text()).then(arguments[1]);", args=[event_url])
            assert '\nid: 4' not in stream and stream.startswith('id: 5\n') and 'replay_answer' in stream
            assert len(session['historical']['ranking']) == 253 and not session['gpu_used'] and not session['search_executed']
            print('DQ_PILOT51_BROWSER_H27_PASS (ranking/4 JPEG oficiales, fixture humana, SSE, recarga; WebGL deshabilitado)')
            return
        if supervised:
            until("document.querySelector('#search-form button')?.textContent.includes('Preparar sesión para autorización')")
            fill("#description", supervised_cpu.DESCRIPTION)
            click("#search-form button")
            until("document.body.textContent.includes('espera autorización Qwen E0')")
            session = json.loads(next((tmp / "sessions").glob("dq-iterative-*/session.json")).read_text())
            sid = session["session_id"]
            api = f"http://127.0.0.1:{api_port}"
            private = f"{api}{supervised_cpu.PRIVATE}/{sid}"
            supervised_cpu.sessions.atomic(tmp / "inbox" / "registrations" / f"{sid}.json", supervised_cpu.registration_for(session))
            response = client.post(f"{private}/register-e0")
            assert response.is_success, response.text
            until("document.body.textContent.includes('Esperando el resultado supervisado de Qwen') && !document.querySelector('#operation-modal')?.open")
            for component in (supervised_cpu.qwen_terminal, supervised_cpu.ct2l_terminal):
                terminal = component(client.get(f"{private}/expected").json())
                supervised_cpu.publish(tmp, terminal)
                response = client.post(f"{private}/terminals/{terminal['operation_id']}")
                assert response.is_success and response.json()["applied"], response.text
                if component is supervised_cpu.qwen_terminal:
                    until("document.body.textContent.includes('Interpretación guardada · CT2L pendiente') && !document.querySelector('.map-result-marker')")
            until("document.querySelectorAll('.map-result-marker').length===10")
            command("refresh")
            until("document.querySelectorAll('.map-result-marker').length===10 && document.body.textContent.includes('DQ-Pilot pendiente de autorización') && !document.querySelector('#freetext-answer-form')")
            assert js("return document.querySelector('.freetext-source').textContent.includes('Simulación CPU');")
            print("DQ_PILOT46_BROWSER_SUPERVISED_CPU_PASS (SSE vivo, Top-10, recarga; WebGL deshabilitado)")
            return
        until("document.querySelector('#search-form button')?.textContent.includes('Iniciar simulación CPU')")
        fill("#description", "Veo una plaza amplia y una torre de ladrillo.")
        click("#search-form button")
        until("document.querySelectorAll('.map-result-marker').length===10 && document.querySelector('#operation-modal')?.textContent.includes('panel visual') && !document.querySelector('.pilot-translation-review')")
        until("document.querySelector('.pilot-translation-review')?.textContent.includes('Original EN') && !document.querySelector('#operation-modal')?.open")
        assert js("return !document.querySelector('#freetext-answer-form') && document.querySelector('.freetext-panel').textContent.includes('Simulación CPU');")
        first = js("return document.querySelector('.map-result-marker.is-top-result').getAttribute('aria-label');")
        command("refresh")
        until("document.querySelector('.pilot-translation-review')?.textContent.includes('Traducción ES')")
        replies = ["Veo un reloj en la fachada.", "También hay un arco.", "El arco está a la izquierda."]
        for index, reply in enumerate(replies, 1):
            until(f"document.querySelector('.pilot-translation-review')?.textContent.includes('rasgo estable {index}')")
            if index == 2:
                assert js("return document.querySelectorAll('.map-result-marker').length;") == 10
                assert js("return document.querySelector('.freetext-accumulated').textContent.includes(arguments[0]);", replies[0])
                assert js("return document.querySelector('.map-result-marker.is-top-result').getAttribute('aria-label');") != first
            fill("#pilot-translation-declaration", "Aceptación explícita de esta traducción simulada.")
            click('[data-pilot-translation="accept_for_this_technical_pilot"]')
            until("document.querySelector('[data-action=open-dialogue]')")
            click('[data-action="open-dialogue"]')
            until("document.querySelector('#freetext-answer-form')")
            fill("#freetext-answer", reply)
            click('#freetext-answer-form button[type="submit"]')

        until("document.querySelector('.map-primary-actions')?.textContent.includes('RANKING E3') && document.querySelectorAll('.map-result-marker').length===10")
        command("refresh")
        until("document.querySelector('[data-action=open-dialogue]') && document.querySelectorAll('.map-result-marker').length===10")
        click('[data-action="open-dialogue"]')
        until("document.querySelector('#dialogue-modal[open] .freetext-status.status-completed')")
        assert js("return arguments[0].every(text=>document.querySelector('.freetext-accumulated').textContent.includes(text));", replies)
        assert js("return !document.querySelector('#freetext-answer-form') && !document.querySelector('.pilot-translation-review');")
        print("DQ_PILOT45_BROWSER_CPU_FIXTURE_PASS (Firefox, WebGL deshabilitado)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--supervised", action="store_true")
    mode.add_argument("--supervised-visual", action="store_true")
    mode.add_argument("--historical", type=Path)
    main(**vars(parser.parse_args()))
