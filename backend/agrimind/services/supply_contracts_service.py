"""Phase 6 Forward Harvest Off-Take Contracts, FPO Cooperative Pools & Mandi Benchmark Service."""

import secrets

from sqlalchemy.orm.attributes import flag_modified

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.supply_contracts import CooperativePoolOffer, ForwardContract, MandiPriceBenchmark
from agrimind.models.user import User
from agrimind.repositories.farm_repository import FarmRepository
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService


class SupplyContractsService:
    @staticmethod
    def list_contracts(crop_name: str | None = None, status: str | None = None) -> list[dict]:
        query = ForwardContract.query.order_by(ForwardContract.created_at.desc())
        if crop_name:
            query = query.filter(ForwardContract.crop_name.ilike(f"%{crop_name.strip()}%"))
        if status:
            query = query.filter(ForwardContract.status == status)
        return [c.to_dict() for c in query.all()]

    @staticmethod
    def create_contract(user: User, payload: dict) -> dict:
        contract = ForwardContract(
            buyer_id=user.id,
            contract_code=f"FWD-{secrets.token_hex(4).upper()}",
            crop_name=payload["crop_name"].strip(),
            quality_grade=payload.get("quality_grade", "Grade A"),
            contracted_quantity_kg=payload["contracted_quantity_kg"],
            fulfilled_quantity_kg=0.0,
            guaranteed_price_per_kg=payload["guaranteed_price_per_kg"],
            advance_deposit_amount=payload.get("advance_deposit_amount", 0.0),
            delivery_window_start=payload["delivery_window_start"],
            delivery_window_end=payload["delivery_window_end"],
            delivery_district=payload["delivery_district"].strip(),
            status="open",
            terms_notes=payload.get("terms_notes"),
        )
        db.session.add(contract)
        db.session.flush()
        AuditService.log(
            action="marketplace.forward_contract_created",
            entity_type="forward_contract",
            entity_id=contract.id,
            actor=user,
            details={"contract_code": contract.contract_code, "crop": contract.crop_name},
        )
        db.session.commit()
        return contract.to_dict()

    @staticmethod
    def accept_contract(user: User, contract_id: int, farm_id: int) -> dict:
        contract = db.session.get(ForwardContract, contract_id)
        if not contract:
            raise ApiError("Forward contract not found.", status_code=404, code="CONTRACT_NOT_FOUND")
        if contract.status != "open":
            raise ApiError("Only open forward contracts can be accepted.", status_code=400, code="INVALID_CONTRACT_STATE")
        if contract.buyer_id == user.id:
            raise ApiError("Buyer cannot self-accept their own contract.", status_code=400, code="SELF_CONTRACT")

        farm = FarmRepository.get_by_id(farm_id)
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)

        contract.seller_id = user.id
        contract.farm_id = farm.id
        contract.status = "accepted"
        AuditService.log(
            action="marketplace.forward_contract_accepted",
            entity_type="forward_contract",
            entity_id=contract.id,
            actor=user,
            details={"farm_id": farm.id, "contract_code": contract.contract_code},
        )
        db.session.commit()
        return contract.to_dict()

    @staticmethod
    def fulfill_contract(user: User, contract_id: int, delivered_kg: float) -> dict:
        contract = db.session.get(ForwardContract, contract_id)
        if not contract:
            raise ApiError("Forward contract not found.", status_code=404, code="CONTRACT_NOT_FOUND")
        if contract.seller_id != user.id and user.role.name != "admin":
            raise ApiError("Only the contracted seller or admin can record deliveries.", status_code=403, code="FORBIDDEN")
        if contract.status not in {"accepted", "partially_fulfilled"}:
            raise ApiError("Contract must be accepted before recording deliveries.", status_code=400, code="INVALID_STATE")
        if delivered_kg <= 0:
            raise ApiError("Delivered quantity must be positive.", status_code=400, code="INVALID_QUANTITY")

        new_fulfilled = round(float(contract.fulfilled_quantity_kg) + float(delivered_kg), 2)
        contract.fulfilled_quantity_kg = min(float(contract.contracted_quantity_kg), new_fulfilled)
        if float(contract.fulfilled_quantity_kg) >= float(contract.contracted_quantity_kg):
            contract.status = "fulfilled"
        else:
            contract.status = "partially_fulfilled"

        AuditService.log(
            action="marketplace.forward_contract_fulfilled",
            entity_type="forward_contract",
            entity_id=contract.id,
            actor=user,
            details={"delivered_kg": delivered_kg, "status": contract.status},
        )
        db.session.commit()
        return contract.to_dict()

    @staticmethod
    def list_pools(district: str | None = None) -> list[dict]:
        query = CooperativePoolOffer.query.order_by(CooperativePoolOffer.created_at.desc())
        if district:
            query = query.filter(CooperativePoolOffer.district.ilike(f"%{district.strip()}%"))
        return [p.to_dict() for p in query.all()]

    @staticmethod
    def create_pool(user: User, payload: dict) -> dict:
        pool = CooperativePoolOffer(
            coordinator_id=user.id,
            pool_code=f"FPO-{secrets.token_hex(4).upper()}",
            title=payload["title"].strip(),
            crop_name=payload["crop_name"].strip(),
            district=payload["district"].strip(),
            target_quantity_kg=payload["target_quantity_kg"],
            committed_quantity_kg=0.0,
            floor_price_per_kg=payload["floor_price_per_kg"],
            closing_date=payload["closing_date"],
            status="collecting",
            members_json=[],
        )
        db.session.add(pool)
        db.session.flush()
        AuditService.log(
            action="marketplace.coop_pool_created",
            entity_type="cooperative_pool_offer",
            entity_id=pool.id,
            actor=user,
            details={"pool_code": pool.pool_code},
        )
        db.session.commit()
        return pool.to_dict()

    @staticmethod
    def pledge_to_pool(user: User, pool_id: int, farm_id: int, quantity_kg: float) -> dict:
        pool = db.session.get(CooperativePoolOffer, pool_id)
        if not pool:
            raise ApiError("Cooperative pool not found.", status_code=404, code="POOL_NOT_FOUND")
        if pool.status != "collecting":
            raise ApiError("Cooperative pool is no longer collecting pledges.", status_code=400, code="POOL_CLOSED")
        if quantity_kg <= 0:
            raise ApiError("Pledge quantity must be positive.", status_code=400, code="INVALID_QUANTITY")

        farm = FarmRepository.get_by_id(farm_id)
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)

        members = list(pool.members_json or [])
        members.append(
            {
                "farmer_id": user.id,
                "farmer_name": user.full_name,
                "farm_id": farm.id,
                "farm_name": farm.name,
                "pledged_kg": round(float(quantity_kg), 2),
            }
        )
        pool.members_json = members
        flag_modified(pool, "members_json")
        pool.committed_quantity_kg = round(float(pool.committed_quantity_kg) + float(quantity_kg), 2)
        if float(pool.committed_quantity_kg) >= float(pool.target_quantity_kg):
            pool.status = "locked_buyer"

        AuditService.log(
            action="marketplace.coop_pool_pledged",
            entity_type="cooperative_pool_offer",
            entity_id=pool.id,
            actor=user,
            details={"farm_id": farm.id, "pledged_kg": quantity_kg},
        )
        db.session.commit()
        return pool.to_dict()

    @staticmethod
    def list_benchmarks(crop_name: str | None = None) -> list[dict]:
        query = MandiPriceBenchmark.query.order_by(
            MandiPriceBenchmark.price_date.desc(), MandiPriceBenchmark.id.desc()
        )
        if crop_name:
            query = query.filter(MandiPriceBenchmark.crop_name.ilike(f"%{crop_name.strip()}%"))
        return [b.to_dict() for b in query.all()]

    @staticmethod
    def add_benchmark(user: User, payload: dict) -> dict:
        row = MandiPriceBenchmark(
            recorded_by_id=user.id,
            market_name=payload["market_name"].strip(),
            district=payload["district"].strip(),
            state=payload["state"].strip(),
            crop_name=payload["crop_name"].strip(),
            variety=payload.get("variety"),
            price_date=payload["price_date"],
            min_price_quintal=payload["min_price_quintal"],
            modal_price_quintal=payload["modal_price_quintal"],
            max_price_quintal=payload["max_price_quintal"],
            arrival_tonnes=payload.get("arrival_tonnes", 15.0),
        )
        db.session.add(row)
        db.session.flush()
        AuditService.log(
            action="marketplace.mandi_benchmark_recorded",
            entity_type="mandi_price_benchmark",
            entity_id=row.id,
            actor=user,
            details={"market": row.market_name, "crop": row.crop_name, "modal": float(row.modal_price_quintal)},
        )
        db.session.commit()
        return row.to_dict()

    @staticmethod
    def get_contract_parity(crop_name: str, offered_price_per_kg: float) -> dict:
        latest = (
            MandiPriceBenchmark.query.filter(MandiPriceBenchmark.crop_name.ilike(f"%{crop_name.strip()}%"))
            .order_by(MandiPriceBenchmark.price_date.desc())
            .first()
        )
        if not latest:
            return {
                "crop_name": crop_name,
                "benchmark_available": False,
                "offered_price_per_kg": offered_price_per_kg,
            }
        modal_kg = round(float(latest.modal_price_quintal) / 100.0, 2)
        premium_pct = round(((offered_price_per_kg - modal_kg) / max(0.01, modal_kg)) * 100.0, 2)
        return {
            "crop_name": crop_name,
            "benchmark_available": True,
            "market_name": latest.market_name,
            "modal_price_per_kg": modal_kg,
            "offered_price_per_kg": offered_price_per_kg,
            "parity_premium_pct": premium_pct,
        }

    @staticmethod
    def get_mandi_volatility_analytics(crop_name: str) -> dict:
        import statistics

        rows = (
            MandiPriceBenchmark.query.filter(MandiPriceBenchmark.crop_name.ilike(f"%{crop_name.strip()}%"))
            .order_by(MandiPriceBenchmark.price_date.asc(), MandiPriceBenchmark.id.asc())
            .all()
        )
        if not rows:
            return {
                "crop_name": crop_name,
                "sample_count": 0,
                "latest_modal_per_kg": None,
                "mean_modal_per_kg": None,
                "spread_pct": 0.0,
                "cv_volatility_pct": 0.0,
                "trend_direction": "flat",
                "hedging_signal": "insufficient_data",
            }

        modals_kg = [round(float(r.modal_price_quintal) / 100.0, 2) for r in rows]
        mean_val = round(sum(modals_kg) / len(modals_kg), 2)
        stdev_val = statistics.pstdev(modals_kg) if len(modals_kg) >= 2 else 0.0
        cv_pct = round((stdev_val / max(0.01, mean_val)) * 100.0, 2)
        spread_pct = round(((max(modals_kg) - min(modals_kg)) / max(0.01, mean_val)) * 100.0, 2)

        if len(modals_kg) >= 2:
            delta = modals_kg[-1] - modals_kg[0]
            trend = "rising" if delta > mean_val * 0.02 else ("falling" if delta < -mean_val * 0.02 else "flat")
        else:
            trend = "flat"

        signal = "lock_forward_contract" if (cv_pct >= 6.0 or trend == "falling") else "spot_hold_favorable"
        return {
            "crop_name": crop_name,
            "sample_count": len(rows),
            "latest_modal_per_kg": modals_kg[-1],
            "mean_modal_per_kg": mean_val,
            "min_modal_per_kg": min(modals_kg),
            "max_modal_per_kg": max(modals_kg),
            "spread_pct": spread_pct,
            "cv_volatility_pct": cv_pct,
            "trend_direction": trend,
            "hedging_signal": signal,
        }

    @staticmethod
    def list_pool_settlements(pool_id: int | None = None) -> list[dict]:
        from agrimind.models.supply_contracts_settlement import CooperativePoolSettlement

        query = CooperativePoolSettlement.query.order_by(CooperativePoolSettlement.settled_at.desc())
        if pool_id is not None:
            query = query.filter(CooperativePoolSettlement.pool_id == int(pool_id))
        return [row.to_dict() for row in query.all()]

    @staticmethod
    def settle_pool(
        user: User,
        pool_id: int,
        buyer_name: str,
        final_price_per_kg: float,
        commission_pct: float = 2.5,
    ) -> dict:
        from datetime import UTC, datetime
        from agrimind.models.finance import FinanceTransaction
        from agrimind.models.supply_contracts_settlement import CooperativePoolSettlement

        pool = db.session.get(CooperativePoolOffer, pool_id)
        if not pool:
            raise ApiError("Cooperative pool not found.", status_code=404, code="POOL_NOT_FOUND")
        if pool.status not in {"collecting", "locked_buyer"}:
            raise ApiError("Cooperative pool has already been settled or closed.", status_code=400, code="POOL_ALREADY_SETTLED")

        role_name = str(getattr(user.role, "name", user.role) or "")
        if pool.coordinator_id != user.id and role_name not in {"admin", "super_admin"}:
            raise ApiError(
                "Only the pool coordinator or an administrator can settle FPO payouts.",
                status_code=403,
                code="FORBIDDEN",
            )

        members = list(pool.members_json or [])
        if not members:
            raise ApiError("Cannot settle an empty cooperative pool.", status_code=400, code="EMPTY_POOL")

        final_price = float(final_price_per_kg)
        if final_price <= 0:
            raise ApiError("Final settlement price must be positive.", status_code=400, code="INVALID_PRICE")
        if final_price < float(pool.floor_price_per_kg):
            raise ApiError(
                f"Final price ₹{final_price}/kg is below guaranteed floor price ₹{pool.floor_price_per_kg}/kg.",
                status_code=400,
                code="BELOW_FLOOR_PRICE",
            )
        fee_pct = float(commission_pct)
        if fee_pct < 0 or fee_pct > 25:
            raise ApiError("FPO commission percentage must be between 0 and 25.", status_code=400, code="INVALID_COMMISSION")

        total_kg = round(sum(float(m.get("pledged_kg") or m.get("quantity_kg") or 0.0) for m in members), 2)
        if total_kg <= 0:
            raise ApiError("Pooled quantity must be positive.", status_code=400, code="INVALID_QUANTITY")

        gross_proceeds = round(total_kg * final_price, 2)
        commission_amount = round(gross_proceeds * (fee_pct / 100.0), 2)
        net_distributable = round(gross_proceeds - commission_amount, 2)
        settlement_code = f"SETTLE-{secrets.token_hex(4).upper()}"
        tx_date = datetime.now(UTC).date()
        clean_buyer = buyer_name.strip()

        member_payouts: list[dict] = []
        allocated_net = 0.0
        for idx, member in enumerate(members):
            pledged_kg = float(member.get("pledged_kg") or member.get("quantity_kg") or 0.0)
            share_ratio = pledged_kg / total_kg
            gross_payout = round(gross_proceeds * share_ratio, 2)
            if idx == len(members) - 1:
                net_payout = round(net_distributable - allocated_net, 2)
            else:
                net_payout = round(net_distributable * share_ratio, 2)
                allocated_net = round(allocated_net + net_payout, 2)

            ledger_code = f"FIN-{secrets.token_hex(5).upper()}"
            tx = FinanceTransaction(
                farm_id=int(member["farm_id"]),
                plot_id=None,
                recorded_by_id=user.id,
                ledger_code=ledger_code,
                entry_type="income",
                category="cooperative_pool_payout",
                crop_name=pool.crop_name,
                season=None,
                transaction_date=tx_date,
                amount=net_payout,
                payment_method="bank_transfer",
                counterparty=clean_buyer,
                reference_no=settlement_code,
                description=f"FPO Pool {pool.pool_code} settlement ({round(share_ratio * 100.0, 2)}% share)",
            )
            db.session.add(tx)
            db.session.flush()
            member_payouts.append(
                {
                    "farmer_id": member.get("farmer_id"),
                    "farmer_name": member.get("farmer_name"),
                    "farm_id": member.get("farm_id"),
                    "farm_name": member.get("farm_name"),
                    "pledged_kg": round(pledged_kg, 2),
                    "share_pct": round(share_ratio * 100.0, 2),
                    "gross_payout": gross_payout,
                    "net_payout": net_payout,
                    "finance_transaction_id": tx.id,
                    "ledger_code": ledger_code,
                }
            )

        settlement = CooperativePoolSettlement(
            pool_id=pool.id,
            settled_by_id=user.id,
            settlement_code=settlement_code,
            buyer_name=clean_buyer,
            final_price_per_kg=round(final_price, 2),
            total_quantity_kg=total_kg,
            gross_proceeds=gross_proceeds,
            commission_pct=round(fee_pct, 2),
            commission_amount=commission_amount,
            net_distributable_amount=net_distributable,
            member_payouts_json=member_payouts,
            settled_at=datetime.now(UTC),
        )
        db.session.add(settlement)
        pool.status = "settled"
        db.session.flush()

        AuditService.log(
            action="marketplace.coop_pool_settled",
            entity_type="cooperative_pool_offer",
            entity_id=pool.id,
            actor=user,
            details={
                "settlement_code": settlement_code,
                "buyer_name": clean_buyer,
                "final_price_per_kg": round(final_price, 2),
                "net_distributable_amount": net_distributable,
                "member_count": len(member_payouts),
            },
        )
        db.session.commit()
        return settlement.to_dict()
