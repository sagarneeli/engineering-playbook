import sys

service = {"name": "web", "selector": {"app": "web"}}
pods = [{"name": "web-1", "labels": {"app": "webapp"}}, {"name": "web-2", "labels": {"app": "webapp"}}]

def endpoints():
    return [p["name"] for p in pods if service["selector"].items() <= p["labels"].items()]

def agent(answer):
    print("1. selector:", service["selector"])
    print("2. endpoints:", endpoints())
    print("3. pod labels:", pods[0]["labels"])
    patch = {"app": pods[0]["labels"]["app"]}
    print("4. proposed patch: selector ->", patch)
    if answer != "yes":
        print("5. not approved: nothing changed")
    else:
        service["selector"] = patch
        print("5. applied")
    print("endpoints now:", endpoints())

agent(sys.argv[1])
