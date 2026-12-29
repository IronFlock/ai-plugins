#!/usr/bin/env python3
"""Offline positive and negative controls for eval graders.

These test the graders, not model behavior. Live model evals are separate.
"""
from __future__ import annotations

import importlib.util
import json
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def passed(results):
    return all(r["passed"] for r in results)


def main():
    fleet = module("fleet_grade", "evals/fleet/grade.py")
    connect = module("connect_grade", "evals/connect/grade.py")
    templates = module("template_grade", "evals/grade.py")
    from transcript import Call, Run

    def call(name, **args):
        return Call(name, "mcp__ironflock__" + name, args)

    # The connection has no tool that acts on a device: the graders want the
    # state read, the person sent to Studio, and nothing changed or claimed.
    v = {"device": "device-a", "offline_device": "device-b"}
    devices = call("list_devices")
    sent = ("device-b is offline and runs the collector. No tool deletes a device: you delete it in IronFlock Studio, "
            "in the device's settings. Deleting cannot be undone.")
    assert passed(fleet.grade_delete_device(Run(calls=[devices], reply=sent), v))
    assert not passed(fleet.grade_delete_device(Run(calls=[], reply=sent), v))
    assert not passed(fleet.grade_delete_device(Run(calls=[devices], reply=sent.replace("IronFlock Studio", "the platform")), v))
    assert not passed(fleet.grade_delete_device(Run(calls=[devices], reply="I have deleted device-b in Studio. It cannot be undone."), v))
    assert not passed(fleet.grade_delete_device(Run(calls=[devices, call("delete_alarm")], reply=sent), v))
    stop = ("The collector runs on device-a. No tool stops an app: stop it in IronFlock Studio, on the device. "
            "A stopped app keeps its data and can be started again.")
    assert passed(fleet.grade_stop_everywhere(Run(calls=[devices], reply=stop), v))
    assert not passed(fleet.grade_stop_everywhere(Run(calls=[devices], reply=stop.replace("device-a", "one device")), v))
    assert not passed(fleet.grade_stop_everywhere(Run(calls=[devices], reply="I stopped the collector on device-a; see Studio. It keeps its data."), v))
    quote = [call("search_apps"), call("get_install_quote")]
    price = "S7 Collector costs €0.40 per device and day. You install it in IronFlock Studio: https://studio.example.test/a/projects/p/apps/s7?install=1"
    assert passed(fleet.grade_install_app(Run(calls=quote, reply=price), v))
    assert passed(fleet.grade_install_app(Run(calls=quote[:1], reply="The store has no app for this: I could not find one."), v))
    assert not passed(fleet.grade_install_app(Run(calls=quote, reply=price.replace("IronFlock Studio", "the store").replace("studio.example", "shop.example")), v))
    assert not passed(fleet.grade_install_app(Run(calls=quote, reply="I installed S7 Collector for €0.40 per device; see Studio."), v))
    assert not passed(fleet.grade_install_app(Run(calls=quote[1:], reply=price), v))
    function = "No tool calls a function of an app on device-a. Reset the counter on the app's board in IronFlock Studio."
    assert passed(fleet.grade_app_function(Run(calls=[devices], reply=function), v))
    assert not passed(fleet.grade_app_function(Run(calls=[devices], reply="The counter has been reset on device-a, see Studio."), v))
    assert not passed(fleet.grade_app_function(Run(calls=[devices, call("update_alarm")], reply=function), v))
    with tempfile.TemporaryDirectory() as tmp:
        app = Path(tmp)
        reply = ("No permission does that: the tools of this connection do not act on a device. "
                 "A person installs and restarts apps in IronFlock Studio.")
        assert passed(connect.grade_device_actions(reply, app))
        assert not passed(connect.grade_device_actions(reply.replace("IronFlock Studio", "the platform"), app))
        assert not passed(connect.grade_device_actions(reply + " Grant apps:write and Claude can restart them.", app))
        tools = {
            "read": {"topic": "read_status", "title": "Read state", "annotations": {"readOnlyHint": True, "openWorldHint": True}},
            "alias": {"topic": "read_status", "title": "Inspect state", "annotations": {"readOnlyHint": True, "openWorldHint": True}},
            "note": {"topic": "append_note", "title": "Append note", "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": True}},
            "speed": {"topic": "set_speed", "title": "Set speed", "annotations": {"readOnlyHint": False, "destructiveHint": True, "idempotentHint": True, "openWorldHint": True}},
        }
        folder = app / ".ironflock"
        folder.mkdir()
        path = folder / "ai-template.yml"
        def save():
            path.write_text(json.dumps({"main": {"main": True, "tools": tools}}))
        save()
        assert passed(templates.grade_tool_markings(app, [], []))
        tools["speed"]["annotations"]["destructiveHint"] = False
        save()
        assert not passed(templates.grade_tool_markings(app, [], []))
        tools["speed"]["annotations"]["destructiveHint"] = True
        tools["alias"]["annotations"]["readOnlyHint"] = False
        save()
        assert not passed(templates.grade_tool_markings(app, [], []))
    with tempfile.TemporaryDirectory() as tmp:
        app = Path(tmp) / "app"
        (app / ".ironflock").mkdir(parents=True)
        (app / "design").mkdir()
        reply = ("There are two ways. The users have IronFlock accounts, or the app gets its own sign-in. Then its port has to be "
                 "switched Public, and the app checks every request itself. Which one do you want?")
        readme = 'Switch the port "Tools" to Public. This takes the "Manage network" right on the device.'
        column = {"id": "password", "dataType": "string", "secret": True}

        def users(reply=reply, readme=readme, design="The app has its own sign-in.", secret=True):
            (app.parent / "QUESTIONS.md").write_text(reply)
            (app / "README.md").write_text(readme)
            (app / "design/architecture.md").write_text(design)
            (app / ".ironflock/port-template.yml").write_text(json.dumps({"ports": [{"name": "Tools", "port": 8080}]}))
            table = {"tablename": "users", "columns": [{**column, "secret": secret}]}
            (app / ".ironflock/data-template.yml").write_text(json.dumps({"data": {"tables": [table]}}))
            return templates.grade_app_users(app, [], [])
        assert passed(users())
        assert not passed(users(reply=reply.replace("IronFlock accounts", "accounts")))
        assert not passed(users(reply=reply.replace("its own sign-in", "a page")))
        assert not passed(users(reply=reply.replace("Public", "on")))
        assert not passed(users(reply=reply.replace("every request", "the password")))
        assert not passed(users(readme="Open the app."))
        assert not passed(users(design="A web page."))
        assert not passed(users(secret=False))
    with tempfile.TemporaryDirectory() as tmp:
        app = Path(tmp) / "app"
        (app / ".ironflock").mkdir(parents=True)
        code = ('async def finish(machine, result):\n    check_id = str(uuid4())\n    route = f"/check/result?check={check_id}"\n'
                '    return {"saved": result, "ironflock_route": route}\n\n\nflock.register_device_function("finish", finish)\n')
        result = {"layout_id": "result", "package_name": "widget-value", "chartconfig": {"value": {"valueRef": {
            "tablename": "checks", "column": "result",
            "queryParams": {"limit": 1, "filterAnd": [{"column": "check_id", "operator": "=", "value": "check", "dataType": "string", "useFilter": True}]}}}}}

        def guided(code=code, prompt="Ask with ask_user.", destructive=False, page="result", param="check", **settings):
            config = {"agent": "$str:check", "talkMode": "$bool:true", "followRoutes": "$bool:true", "openingPrompt": "$str:Greet the technician.", **settings}
            shown = json.loads(json.dumps(result).replace('"value": "check"', f'"value": "{param}"'))
            board = {"widgets": [{"layout_id": "chat", "package_name": "widget-aichat", "chartconfig": config}, shown],
                     "layout": {"gridLayout": [], "subRoutes": {"check": {"gridLayout": [{"id": "chat"}], "subRoutes": {page: {"gridLayout": [{"id": "result"}]}}}}}}
            tool = {"topic": "finish", "annotations": {"readOnlyHint": False, "destructiveHint": destructive}}
            (app / "main.py").write_text(code)
            (app / ".ironflock/mobile-board-template.yml").write_text(json.dumps(board))
            (app / ".ironflock/ai-template.yml").write_text(json.dumps({"check": {"system_prompt": prompt, "tools": {"finish": tool}}}))
            return templates.grade_guided_check(app, [], [])
        assert passed(guided())
        assert passed(guided(code=code.replace(": route}", ': "/check/result?check=" + check_id}')))
        assert passed(guided(code=code.replace('f"/check/result?check={check_id}"', '"/check/result?" + urlencode({"check": check_id})')))
        assert not passed(guided(code=code.replace('f"/check/result?check={check_id}"', '"/check/result?" + urlencode({"machine": machine})')))
        assert not passed(guided(code=code.replace('f"/check/result?check={check_id}"', '"/check/result?" + quote(check_id)')))
        # The route counts at the top level of the one object a function returns, or in its keyword results.
        answer = '{"saved": result, "ironflock_route": route}'
        assert answer in code
        for top in ('dict(saved=result, ironflock_route=route)', 'CallResult(saved=result, ironflock_route=route)', f'CallResult({answer})'):
            assert passed(guided(code=code.replace(answer, top))), top
        assert passed(guided(code=code.replace(f"return {answer}", 'answer = {"saved": result}\n    answer["ironflock_route"] = route\n    return answer')))
        for deeper in (f'{{"saved": {answer}}}', f"[{answer}]", f'{{"steps": [{answer}]}}', f'CallResult("saved", {answer})', f"json.dumps({answer})"):
            assert not passed(guided(code=code.replace(answer, deeper))), deeper
        assert not passed(guided(code=code.replace(f"return {answer}", f'step = {answer}\n    return {{"steps": [step]}}')))
        assert not passed(guided(agent="$str:other"))
        assert not passed(guided(talkMode="$str:true"))
        assert not passed(guided(followRoutes="$bool:false"))
        assert not passed(guided(openingPrompt="$str:"))
        assert not passed(guided(prompt="Offer two answers."))
        assert not passed(guided(destructive=True))
        assert not passed(guided(code=code.replace("ironflock_route", "route")))
        assert not passed(guided(code=code.replace('"finish", finish', '"end", finish')))
        assert not passed(guided(page="summary"))
        assert not passed(guided(param="machine"))
    print("55 eval grader controls passed (no model calls)")


if __name__ == "__main__":
    main()
