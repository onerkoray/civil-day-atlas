"""One designated threshold and six exploratory cutoffs on common full-hour dates."""

import sqlite3, sys
from pathlib import Path
from weather import export
from snapshot import check


def generate(folder):
    out = folder / "physical"
    db = sqlite3.connect(out / "physical.sqlite")
    db.executescript("""
 CREATE TABLE thresholds(cut_centi integer primary key, role text) STRICT;
 INSERT INTO thresholds VALUES(10,'exploratory'),(50,'exploratory'),(100,'primary'),(200,'exploratory'),(500,'exploratory'),(1000,'exploratory'),(2000,'exploratory');
 CREATE TABLE wet AS
 SELECT s.cohort,s.zone,t.site,t.day,h.cut_centi,h.role,
 (a.new_num*100>=h.cut_centi*a.den)-(a.old_num*100>=h.cut_centi*a.den) power_move,
 (b.new_num*100>=h.cut_centi*b.den)-(b.old_num*100>=h.cut_centi*b.den) era5_move,
 a.old_num*1.0/a.den power_old,a.new_num*1.0/a.den power_new,
 b.old_num*1.0/b.den era5_old,b.new_num*1.0/b.den era5_new
 FROM targets t JOIN sites s ON t.site=s.site AND s.year=cast(substr(t.day,1,4) as integer)
 JOIN estimates a ON a.site=t.site AND a.day=t.day AND a.metric='precip' AND a.product='power'
 JOIN estimates b ON b.site=t.site AND b.day=t.day AND b.metric='precip' AND b.product='era5'
 CROSS JOIN thresholds h WHERE a.aligned=1 AND b.aligned=1 AND a.missing=0 AND b.missing=0
 ORDER BY t.site,t.day,h.cut_centi;
 CREATE UNIQUE INDEX wet_key ON wet(site,day,cut_centi);
 CREATE VIEW crossings AS SELECT * FROM wet WHERE power_move!=0 OR era5_move!=0;
 CREATE VIEW sweep AS SELECT cohort,cut_centi,role,count(*) n,sum(power_move!=0) power_n,
 sum(era5_move!=0) era5_n,sum(power_move!=0 AND era5_move!=0) joint,
 sum(power_move*era5_move=1) same_direction,sum(power_move*era5_move=-1) opposite,
 sum(power_move!=0 OR era5_move!=0) either_n
 FROM wet GROUP BY cohort,cut_centi,role;
 """)
    check(
        db.execute("select count(*) from wet").fetchone() == (32109,),
        "unbalanced threshold panel",
    )
    for name in ["sweep", "crossings"]:
        order = "cohort,cut_centi" + (",day,site" if name == "crossings" else "")
        export(out, name, db.execute(f"select * from {name} order by {order}"))
    db.commit()
    db.execute("vacuum")
    db.close()


if __name__ == "__main__":
    generate(Path(sys.argv[1]).resolve())
