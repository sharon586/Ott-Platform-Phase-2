from fastapi import APIRouter, Depends, BackgroundTasks
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta
from typing import Optional
import csv, io, json
from core.database import get_db
from core.deps import get_current_admin
from models.models import User, Subscription, Content, WatchHistory, UserCredit, PlanType, AdminAuditLog

router = APIRouter(prefix="/reports", tags=["Reports"])

PLAN_PRICES = {PlanType.free: 0, PlanType.basic: 829, PlanType.premium: 1659}


def get_report_data(db: Session, month: int, year: int) -> dict:
    premium_count = db.query(Subscription).filter(Subscription.plan == PlanType.premium, Subscription.is_active == True).count()
    basic_count = db.query(Subscription).filter(Subscription.plan == PlanType.basic, Subscription.is_active == True).count()
    free_count = db.query(Subscription).filter(Subscription.plan == PlanType.free).count()
    premium_rev = premium_count * PLAN_PRICES[PlanType.premium]
    basic_rev = basic_count * PLAN_PRICES[PlanType.basic]
    total_rev = premium_rev + basic_rev
    credits_total = float(db.query(func.sum(UserCredit.amount)).scalar() or 0)
    active = db.query(Subscription).filter(Subscription.is_active == True, Subscription.is_paused == False).count()
    paused = db.query(Subscription).filter(Subscription.is_paused == True).count()
    cancelled = db.query(Subscription).filter(Subscription.is_active == False).count()
    total_users = db.query(User).count()
    total_content = db.query(Content).count()
    total_views = db.query(WatchHistory).count()

    return {
        "month": month, "year": year,
        "total_users": total_users,
        "total_content": total_content,
        "total_views": total_views,
        "premium_count": premium_count, "premium_revenue": premium_rev,
        "basic_count": basic_count, "basic_revenue": basic_rev,
        "free_count": free_count,
        "total_revenue": total_rev,
        "credits_issued": credits_total,
        "net_revenue": total_rev - credits_total,
        "active_subscriptions": active,
        "paused_subscriptions": paused,
        "cancelled_subscriptions": cancelled,
        "generated_at": datetime.utcnow().isoformat(),
    }


@router.get("/monthly/csv")
def download_monthly_csv(
    month: Optional[int] = None,
    year: Optional[int] = None,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    now = datetime.utcnow()
    month = month or now.month
    year = year or now.year
    data = get_report_data(db, month, year)

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(["ArcticStream OTT Platform — Monthly Revenue Report"])
    writer.writerow([f"Period: {month}/{year}"])
    writer.writerow([f"Generated: {data['generated_at']}"])
    writer.writerow([])

    writer.writerow(["SUBSCRIPTION PLAN DISTRIBUTION"])
    writer.writerow(["Plan", "Count", "Revenue (INR)"])
    writer.writerow(["Premium", data["premium_count"], f"₹{data['premium_revenue']}"])
    writer.writerow(["Basic", data["basic_count"], f"₹{data['basic_revenue']}"])
    writer.writerow(["Free", data["free_count"], "₹0"])
    writer.writerow([])

    writer.writerow(["REVENUE SUMMARY"])
    writer.writerow(["Gross Revenue", f"₹{data['total_revenue']}"])
    writer.writerow(["Credits Issued", f"₹{data['credits_issued']}"])
    writer.writerow(["Net Revenue", f"₹{data['net_revenue']}"])
    writer.writerow([])

    writer.writerow(["SUBSCRIPTION STATUS"])
    writer.writerow(["Active", data["active_subscriptions"]])
    writer.writerow(["Paused", data["paused_subscriptions"]])
    writer.writerow(["Cancelled", data["cancelled_subscriptions"]])
    writer.writerow([])

    writer.writerow(["PLATFORM METRICS"])
    writer.writerow(["Total Users", data["total_users"]])
    writer.writerow(["Total Content", data["total_content"]])
    writer.writerow(["Total Views", data["total_views"]])

    # User details
    writer.writerow([])
    writer.writerow(["USER SUBSCRIPTION DETAILS"])
    writer.writerow(["Username", "Email", "Plan", "Status", "Expires At", "Discount %"])
    users = db.query(User).all()
    for u in users:
        sub = u.subscription
        if sub:
            writer.writerow([
                u.username, u.email, sub.plan,
                "Paused" if sub.is_paused else ("Active" if sub.is_active else "Cancelled"),
                sub.expires_at.strftime("%Y-%m-%d") if sub.expires_at else "N/A",
                sub.discount_percent,
            ])

    output.seek(0)
    filename = f"arcticstream_report_{year}_{month:02d}.csv"
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.get("/monthly/pdf")
def download_monthly_pdf(
    month: Optional[int] = None,
    year: Optional[int] = None,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    now = datetime.utcnow()
    month = month or now.month
    year = year or now.year
    data = get_report_data(db, month, year)

    month_name = datetime(year, month, 1).strftime("%B %Y")

    # Build HTML for PDF
    html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<style>
  body {{ font-family: Arial, sans-serif; margin: 40px; color: #1a1a2e; }}
  .header {{ background: linear-gradient(135deg, #0e2a47, #133659); color: white; padding: 30px; border-radius: 12px; margin-bottom: 30px; }}
  .header h1 {{ margin: 0; font-size: 24px; }}
  .header p {{ margin: 5px 0 0; opacity: 0.8; font-size: 14px; }}
  .section {{ margin-bottom: 25px; }}
  .section h2 {{ color: #14b8a6; font-size: 16px; border-bottom: 2px solid #14b8a6; padding-bottom: 6px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th {{ background: #0e2a47; color: white; padding: 10px; text-align: left; }}
  td {{ padding: 8px 10px; border-bottom: 1px solid #e0e0e0; }}
  tr:nth-child(even) td {{ background: #f8f9fa; }}
  .metric-grid {{ display: grid; grid-template-columns: repeat(3,1fr); gap: 15px; margin-bottom: 20px; }}
  .metric {{ background: #f0f9ff; border-left: 4px solid #14b8a6; padding: 15px; border-radius: 6px; }}
  .metric-value {{ font-size: 22px; font-weight: bold; color: #0e2a47; }}
  .metric-label {{ font-size: 12px; color: #666; margin-top: 4px; }}
  .revenue-highlight {{ background: #0e2a47; color: white; padding: 20px; border-radius: 10px; text-align: center; margin: 20px 0; }}
  .revenue-highlight h2 {{ margin: 0; font-size: 32px; color: #2dd4bf; }}
  .revenue-highlight p {{ margin: 5px 0 0; opacity: 0.8; }}
  .footer {{ text-align: center; font-size: 11px; color: #999; margin-top: 40px; border-top: 1px solid #eee; padding-top: 15px; }}
</style>
</head>
<body>
<div class="header">
  <h1>&#9654; ArcticStream OTT Platform</h1>
  <p>Monthly Revenue &amp; Subscription Report — {month_name}</p>
  <p>Generated: {data['generated_at']}</p>
</div>

<div class="metric-grid">
  <div class="metric"><div class="metric-value">{data['total_users']}</div><div class="metric-label">Total Users</div></div>
  <div class="metric"><div class="metric-value">{data['active_subscriptions']}</div><div class="metric-label">Active Subscriptions</div></div>
  <div class="metric"><div class="metric-value">{data['total_views']}</div><div class="metric-label">Total Views</div></div>
</div>

<div class="revenue-highlight">
  <p>Net Revenue for {month_name}</p>
  <h2>&#8377;{data['net_revenue']:,.0f}</h2>
  <p>Gross: &#8377;{data['total_revenue']:,.0f} | Credits: &#8377;{data['credits_issued']:,.0f}</p>
</div>

<div class="section">
  <h2>Plan Distribution</h2>
  <table>
    <tr><th>Plan</th><th>Subscribers</th><th>Price/Month</th><th>Revenue</th></tr>
    <tr><td>&#128142; Premium</td><td>{data['premium_count']}</td><td>&#8377;1,659</td><td>&#8377;{data['premium_revenue']:,}</td></tr>
    <tr><td>&#11088; Basic</td><td>{data['basic_count']}</td><td>&#8377;829</td><td>&#8377;{data['basic_revenue']:,}</td></tr>
    <tr><td>&#127754; Free</td><td>{data['free_count']}</td><td>&#8377;0</td><td>&#8377;0</td></tr>
  </table>
</div>

<div class="section">
  <h2>Subscription Status</h2>
  <table>
    <tr><th>Status</th><th>Count</th></tr>
    <tr><td>&#10003; Active</td><td>{data['active_subscriptions']}</td></tr>
    <tr><td>&#9646; Paused</td><td>{data['paused_subscriptions']}</td></tr>
    <tr><td>&#10007; Cancelled</td><td>{data['cancelled_subscriptions']}</td></tr>
  </table>
</div>

<div class="section">
  <h2>Platform Content Metrics</h2>
  <table>
    <tr><th>Metric</th><th>Value</th></tr>
    <tr><td>Total Content Items</td><td>{data['total_content']}</td></tr>
    <tr><td>Total Stream Views</td><td>{data['total_views']}</td></tr>
    <tr><td>Credits Issued</td><td>&#8377;{data['credits_issued']:,.0f}</td></tr>
  </table>
</div>

<div class="footer">
  ArcticStream OTT Platform &mdash; Confidential Report &mdash; {month_name}<br>
  Generated automatically by ArcticStream Reporting Engine
</div>
</body>
</html>"""

    return StreamingResponse(
        iter([html.encode()]),
        media_type="text/html",
        headers={"Content-Disposition": f"attachment; filename=arcticstream_report_{year}_{month:02d}.html"},
    )


@router.get("/audit-logs/csv")
def download_audit_logs_csv(
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    logs = db.query(AdminAuditLog).order_by(AdminAuditLog.created_at.desc()).limit(1000).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Admin Email", "Action", "Affected User", "Details", "Timestamp"])
    for log in logs:
        writer.writerow([
            log.id, log.admin_email, log.action,
            log.affected_user_email or "N/A",
            log.details or "", log.created_at.isoformat(),
        ])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=audit_logs.csv"},
    )


@router.get("/summary")
def report_summary(db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    now = datetime.utcnow()
    return get_report_data(db, now.month, now.year)
