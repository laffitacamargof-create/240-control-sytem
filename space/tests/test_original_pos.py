from fastapi.testclient import TestClient
from app import main

def test_pos_ticket_and_partial_return(tmp_path, monkeypatch):
    monkeypatch.setattr(main,"DB_PATH",tmp_path/"pos.sqlite3")
    with TestClient(main.app) as client:
        recipes=client.get("/api/original/recipes").json()
        assert recipes
        recipe=recipes[0]
        price=float(recipe["PVenta"] or 0)
        before=client.get("/api/original/stock").json()
        created=client.post("/api/original/pos",json={
            "total_cash":price,"total_transfer":0,
            "items":[{"code":str(recipe["Codigo"]),"quantity":1,"unit_price":price}]
        })
        assert created.status_code==201,created.text
        sale_id=created.json()["id"]
        detail=client.get("/api/original/pos/"+str(sale_id)).json()
        assert len(detail["items"])==1
        returned=client.post("/api/original/pos/"+str(sale_id)+"/return",json={
            "total_cash":price/2,"total_transfer":0,
            "items":[{"code":str(recipe["Codigo"]),"quantity":0.5}]
        })
        assert returned.status_code==200,returned.text
        detail=client.get("/api/original/pos/"+str(sale_id)).json()
        assert abs(float(detail["items"][0]["Cantidad"])-0.5)<1e-6
        assert len(detail["returns"])==1
        after=client.get("/api/original/stock").json()
        assert len(before)==len(after)
        assert all(abs(x["stock"]-y["stock"])<1e-8 for x,y in zip(before,after))


def test_pos_multi_item_ticket_and_multi_item_return(tmp_path, monkeypatch):
    monkeypatch.setattr(main,"DB_PATH",tmp_path/"pos-multi.sqlite3")
    with TestClient(main.app) as client:
        recipes=[x for x in client.get("/api/original/recipes").json() if x.get("Codigo")][:2]
        assert len(recipes)==2
        items=[{"code":str(x["Codigo"]),"quantity":1,"unit_price":float(x["PVenta"] or 0)} for x in recipes]
        total=sum(x["quantity"]*x["unit_price"] for x in items)
        created=client.post("/api/original/pos",json={
            "total_cash":total,"total_transfer":0,"items":items
        })
        assert created.status_code==201,created.text
        sale_id=created.json()["id"]
        detail=client.get("/api/original/pos/"+str(sale_id)).json()
        assert len(detail["items"])==2
        returned=client.post("/api/original/pos/"+str(sale_id)+"/return",json={
            "total_cash":total/2,"total_transfer":0,
            "items":[{"code":str(x["Codigo"]),"quantity":0.5} for x in recipes]
        })
        assert returned.status_code==200,returned.text
        final=client.get("/api/original/pos/"+str(sale_id)).json()
        assert len(final["returns"])==1
        assert all(abs(float(x["Cantidad"])-0.5)<1e-8 for x in final["items"])


def test_duplicate_pos_lines_return_fifo_and_cannot_refund_more_than_collected(tmp_path, monkeypatch):
    monkeypatch.setattr(main,"DB_PATH",tmp_path/"pos-duplicate-lines.sqlite3")
    with TestClient(main.app) as client:
        recipe=client.get("/api/original/recipes").json()[0]
        code=str(recipe["Codigo"])
        price=float(recipe["PVenta"] or 0)
        created=client.post("/api/original/pos",json={
            "total_cash":price*2,"total_transfer":0,
            "items":[
                {"code":code,"quantity":1,"unit_price":price},
                {"code":code,"quantity":1,"unit_price":price}
            ]
        })
        assert created.status_code==201,created.text
        sale_id=created.json()["id"]
        detail=client.get("/api/original/pos/"+str(sale_id)).json()
        assert len(detail["items"])==2
        first=client.post("/api/original/pos/"+str(sale_id)+"/return",json={
            "total_cash":price,"total_transfer":0,
            "items":[{"code":code,"quantity":1.5}]
        })
        assert first.status_code==200,first.text
        detail=client.get("/api/original/pos/"+str(sale_id)).json()
        assert abs(sum(float(x["Cantidad"]) for x in detail["items"])-0.5)<1e-8
        over_refund=client.post("/api/original/pos/"+str(sale_id)+"/return",json={
            "total_cash":price*1.1,"total_transfer":0,
            "items":[{"code":code,"quantity":0.5}]
        })
        assert over_refund.status_code==400,over_refund.text
        valid=client.post("/api/original/pos/"+str(sale_id)+"/return",json={
            "total_cash":price,"total_transfer":0,
            "items":[{"code":code,"quantity":0.5}]
        })
        assert valid.status_code==200,valid.text
