from decimal import Decimal
from django.db import models
from ..models import PricingTier

class PricingService:
    @staticmethod
    def calculate_cost(user, liters):
        """
        Calculate water cost based on user's pricing plan and tiers.
        Returns: {
            'totalCost': Decimal,
            'pricePerHundredLiters': Decimal,
            'breakdown': list
        }
        """
        liters = Decimal(str(liters))
        if liters <= 0:
            return {
                'totalCost': Decimal('0.00'),
                'pricePerHundredLiters': user.ordinary_rate,
                'breakdown': []
            }

        if user.pricing_plan_type == 'ordinary':
            rate = user.ordinary_rate
            cost = (liters / Decimal('100')) * rate
            return {
                'totalCost': cost.quantize(Decimal('0.01')),
                'pricePerHundredLiters': rate,
                'breakdown': [{
                    'liters': float(liters),
                    'rate': float(rate),
                    'cost': float(cost.quantize(Decimal('0.01')))
                }]
            }

        # Tiered pricing
        tiers = PricingTier.objects.filter(user=user).order_by('tier_order')
        if not tiers.exists():
            # Fallback to ordinary rate if no tiers defined
            rate = user.ordinary_rate or Decimal('10.00')
            cost = (liters / Decimal('100')) * rate
            return {
                'totalCost': cost.quantize(Decimal('0.01')),
                'pricePerHundredLiters': rate,
                'breakdown': [{
                    'liters': float(liters),
                    'rate': float(rate),
                    'cost': float(cost.quantize(Decimal('0.01')))
                }]
            }

        remaining_liters = liters
        total_cost = Decimal('0.00')
        previous_limit = Decimal('0')
        breakdown = []

        for tier in tiers:
            if remaining_liters <= 0:
                break
            
            tier_limit = Decimal(str(tier.limit_liters))
            tier_rate = Decimal(str(tier.price_per_hundred_liters))
            
            tier_capacity = tier_limit - previous_limit
            liters_in_tier = min(remaining_liters, tier_capacity)
            
            tier_cost = (liters_in_tier / Decimal('100')) * tier_rate
            total_cost += tier_cost
            
            breakdown.append({
                'tierRange': f'{int(previous_limit)}-{int(tier_limit)}L',
                'liters': float(liters_in_tier),
                'rate': float(tier_rate),
                'cost': float(tier_cost.quantize(Decimal('0.01')))
            })
            
            remaining_liters -= liters_in_tier
            previous_limit = tier_limit

        # Handle excess
        if remaining_liters > 0:
            last_tier_rate = tiers.last().price_per_hundred_liters
            excess_cost = (remaining_liters / Decimal('100')) * last_tier_rate
            total_cost += excess_cost
            breakdown.append({
                'tierRange': f'{int(previous_limit)}L+',
                'liters': float(remaining_liters),
                'rate': float(last_tier_rate),
                'cost': float(excess_cost.quantize(Decimal('0.01')))
            })

        avg_rate = (total_cost / (liters / Decimal('100'))).quantize(Decimal('0.01'))
        return {
            'totalCost': total_cost.quantize(Decimal('0.01')),
            'pricePerHundredLiters': avg_rate,
            'breakdown': breakdown
        }
