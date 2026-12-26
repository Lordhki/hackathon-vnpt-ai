"""Playwright-only catalog. Keep both the SQLite file and uploaded proofs in the test directory."""
from datetime import date

import main
import procurement
import bid_proof

app = main.app
folder = main.DB.parent
if not folder.name.startswith("bidsphere-test-") or main.DB.name != "test.sqlite3":
    raise RuntimeError("Expected the temporary Playwright database")
main.DATA = bid_proof.DATA = folder
year = bid_proof.today().year
row = dict(code="IB-E2E", name="Hồ sơ kiểm thử", sector="Hàng hóa", published_on=date.today().isoformat(),
           source_url=None, raw=dict(priceUnit="VND", price="3500000.00", closeDate=f"{year+1}-01-08T09:00:00"))
with procurement.catalog_db() as db:
    procurement.save_notice(db, row, "01")
    procurement.save_material(db, row["code"], "01", "section:1", "Nhân sự và yêu cầu",
                              content={"noiDung": f"""averageRevenue.totalRevenueMin: 1000000
averageRevenue.revenueYear: 1
contractExperience.experienceYear: {year-2}
contractExperience.contractValue: 2000000
Giá trị bảo đảm dự thầu 100000 đồng
Yêu cầu kỹ thuật về máy tính
Biên bản nghiệm thu
isPersonnel: 0"""})
