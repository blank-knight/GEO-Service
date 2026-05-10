from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models import ScanResult
from app.schemas import ScanResultResponse, ScanTriggerRequest
from app.services.analyzer import AnalyzerService
from app.services.scanner import ScannerService

router = APIRouter(prefix="/api/scans", tags=["scans"])


@router.post("/trigger", response_model=list[ScanResultResponse])
async def trigger_scan(data: ScanTriggerRequest, session: AsyncSession = Depends(get_session)):
    scanner = ScannerService(session)
    analyzer = AnalyzerService(session)
    try:
        if data.query_id:
            scans = [await scanner.scan_single(data.query_id)]
        else:
            scans = await scanner.scan_all(data.brand_id)
        if data.analyze:
            scans = [await analyzer.analyze_response(scan.id) for scan in scans]
        return scans
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/results", response_model=list[ScanResultResponse])
async def list_scan_results(brand_id: str | None = None, session: AsyncSession = Depends(get_session)):
    stmt = select(ScanResult).order_by(ScanResult.scanned_at.desc())
    if brand_id:
        stmt = stmt.where(ScanResult.brand_id == brand_id)
    result = await session.execute(stmt)
    return list(result.scalars().all())
