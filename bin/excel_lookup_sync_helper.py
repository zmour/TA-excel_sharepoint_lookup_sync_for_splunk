"""Excel / CSV in SharePoint or OneDrive -> KV Store lookup of this add-on (shared globally) + excel:lookup:sync audit."""
import json
import time
import urllib.parse

import import_declare_test  # noqa: F401
from splunklib import client as splunk_client
from splunklib import modularinput as smi

import entra
import excel_common as xc
import ta_common as tc

ADDON = xc.ADDON


def validate_input(definition):
    if not (definition.parameters.get("site") or "").strip():
        raise ValueError("Site or user is required.")


def splunk_service(inputs):
    u = urllib.parse.urlsplit(inputs.metadata["server_uri"])
    return splunk_client.Service(scheme=u.scheme, host=u.hostname, port=u.port, token=inputs.metadata["session_key"], app=ADDON, owner="nobody")


def publish(service, name, header, records):
    """Create the KV collection and lookup definition if needed, then replace the data."""
    coll = "excel_" + name
    if coll not in [c.name for c in service.kvstore.list()]:
        service.kvstore.create(coll)
    data = service.kvstore[coll].data
    data.delete()
    for i in range(0, len(records), 1000):
        data.batch_save(*records[i:i + 1000])
    fields = ",".join(["_key"] + header)
    path = "/servicesNS/nobody/{}/data/transforms/lookups".format(ADDON)
    try:
        service.post(path + "/" + name, external_type="kvstore", collection=coll, fields_list=fields)
    except Exception:
        service.post(path, name=name, external_type="kvstore", collection=coll, fields_list=fields)
        # raw body: splunklib would take owner/sharing as namespace arguments
        service.post(path + "/" + name + "/acl", headers=[("Content-Type", "application/x-www-form-urlencoded")],
                     body=urllib.parse.urlencode({"sharing": "global", "owner": "nobody", "perms.read": "*", "perms.write": "admin,sc_admin"}))


def stream_events(inputs, event_writer):
    for input_name, item in inputs.inputs.items():
        name = input_name.split("://")[-1]
        logger = tc.get_logger(ADDON, name)
        ev = {"input": name, "lookup": item.get("lookup_name"), "file": item.get("file_path"), "site": item.get("site")}
        try:
            session_key = inputs.metadata["session_key"]
            tc.apply_log_level(logger, session_key, ADDON)
            account = tc.get_account(session_key, ADDON, item["account"])
            client = tc.HttpClient(proxy=tc.get_proxy(session_key, ADDON), logger=logger)
            graph = entra.Graph(client, account)
            drive_id, meta = xc.locate(graph, item.get("location") or "sharepoint", item["site"], item.get("library") or "Documents", item["file_path"])
            ev.update(etag=meta.get("eTag"), modified=meta.get("lastModifiedDateTime"), modified_by=((meta.get("lastModifiedBy") or {}).get("user") or {}).get("email"),
                      size=meta.get("size"))
            ck = tc.Checkpoint(session_key, ADDON, "ta_excel_lookup_checkpoints")
            state = ck.get(name) or {}
            if state.get("etag") == meta.get("eTag") and state.get("lookup") == item["lookup_name"]:
                ev["status"] = "unchanged"
            else:
                data = xc.download(graph, drive_id, meta["id"])
                rows = xc.csv_rows(data) if item["file_path"].lower().endswith(".csv") else xc.xlsx_rows(data, item.get("sheet") or None)
                header, records, skipped = xc.to_records(rows, int(item.get("header_row") or 1), item.get("key_column") or None)
                publish(splunk_service(inputs), item["lookup_name"], header, records)
                ck.set(name, {"etag": meta.get("eTag"), "lookup": item["lookup_name"], "time": int(time.time())})
                ev.update(status="updated", rows=len(records), columns=header, skipped_rows=skipped)
            logger.info("input=%s lookup=%s status=%s rows=%s", name, item["lookup_name"], ev["status"], ev.get("rows"))
        except Exception as e:
            ev.update(status="error", error=str(e)[:300])
            logger.error("input=%s sync failed: %s", name, ev["error"])
        event_writer.write_event(smi.Event(data=json.dumps(ev, separators=(",", ":")), time="%.3f" % time.time(), index=item.get("index"),
                                           sourcetype="excel:lookup:sync", source="excel_lookup_sync:" + name))
