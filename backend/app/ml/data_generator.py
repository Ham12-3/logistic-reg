"""Synthetic data generator for training ML models."""
import random
from datetime import datetime, timedelta
from typing import Optional

import numpy as np
import pandas as pd


class SyntheticDataGenerator:
    """Generate synthetic support ticket data for training."""

    CATEGORIES = [
        "technical",
        "billing",
        "security",
        "feature_request",
        "bug",
        "general",
        "account",
        "integration",
    ]

    TIERS = ["bronze", "silver", "gold", "platinum"]

    TEAMS = ["tier1_support", "tier2_support", "engineering", "billing", "security"]

    # Ticket text templates by category
    TEXT_TEMPLATES = {
        "technical": [
            "Unable to connect to the API endpoint. Getting timeout errors.",
            "Application crashes when trying to export large datasets.",
            "SSL certificate validation failing for our domain.",
            "Performance degradation noticed in the dashboard.",
            "Integration with third-party service stopped working.",
            "Database query timeout on complex reports.",
            "Memory usage spiking during peak hours.",
            "Cannot authenticate users through SSO.",
        ],
        "billing": [
            "Incorrect charges on this month's invoice.",
            "Need to update payment method.",
            "Request for itemized billing statement.",
            "Subscription renewal not processing correctly.",
            "Promotional discount not applied to account.",
            "Need invoice correction for tax purposes.",
            "Duplicate charge appeared on credit card.",
            "Request to change billing cycle date.",
        ],
        "security": [
            "Suspicious login attempt detected on account.",
            "Need to revoke access for former employee.",
            "Request for security audit report.",
            "Two-factor authentication not working.",
            "Password reset link not being received.",
            "Unauthorized API key usage detected.",
            "Need to enable IP whitelisting.",
            "Request for compliance documentation.",
        ],
        "feature_request": [
            "Would like to see dark mode option.",
            "Request for bulk import functionality.",
            "Need ability to schedule automated reports.",
            "Want to customize dashboard widgets.",
            "Request for API rate limit increase.",
            "Would like Slack integration.",
            "Need export to Excel format.",
            "Request for mobile app development.",
        ],
        "bug": [
            "Button click not responding on mobile.",
            "Data not saving when form submitted.",
            "Search results showing incorrect data.",
            "Email notifications arriving late.",
            "Chart visualization rendering incorrectly.",
            "User profile image not uploading.",
            "Download link returning 404 error.",
            "Pagination not working correctly.",
        ],
        "general": [
            "How do I reset my password?",
            "Where can I find the documentation?",
            "Need help understanding pricing tiers.",
            "Question about data retention policy.",
            "How to invite team members?",
            "Request for training session.",
            "Need clarification on terms of service.",
            "General inquiry about product roadmap.",
        ],
        "account": [
            "Cannot access my account after upgrade.",
            "Need to merge two accounts.",
            "Request to change account email address.",
            "Account showing wrong subscription level.",
            "Need to transfer ownership to colleague.",
            "Account locked after multiple login attempts.",
            "Request to delete account and data.",
            "Cannot update company information.",
        ],
        "integration": [
            "Webhook not firing for new events.",
            "OAuth callback returning error.",
            "API response format changed unexpectedly.",
            "Rate limiting more aggressive than documented.",
            "SDK throwing version compatibility error.",
            "Cannot find integration in marketplace.",
            "Sync job failing intermittently.",
            "Need help with custom integration setup.",
        ],
    }

    def __init__(self, seed: Optional[int] = None):
        """Initialize the data generator.

        Args:
            seed: Random seed for reproducibility.
        """
        if seed is not None:
            random.seed(seed)
            np.random.seed(seed)

    def _generate_text(self, category: str) -> str:
        """Generate ticket text based on category.

        Args:
            category: Ticket category.

        Returns:
            Generated ticket text.
        """
        templates = self.TEXT_TEMPLATES.get(category, self.TEXT_TEMPLATES["general"])
        base_text = random.choice(templates)

        # Add some variation
        prefixes = ["", "Urgent: ", "Please help: ", "Issue: ", ""]
        suffixes = [
            "",
            " Please advise.",
            " This is blocking our work.",
            " Need resolution ASAP.",
            " Thanks!",
            "",
        ]

        return f"{random.choice(prefixes)}{base_text}{random.choice(suffixes)}"

    def _calculate_breach_probability(
        self,
        category: str,
        tier: str,
        time_open_minutes: int,
        ticket_count_30d: int,
        last_breach: bool,
        avg_resolution_time: float,
    ) -> float:
        """Calculate probability of SLA breach based on features.

        This creates realistic patterns for the ML model to learn.

        Args:
            category: Ticket category.
            tier: Customer tier.
            time_open_minutes: Time ticket has been open.
            ticket_count_30d: Customer ticket count in last 30 days.
            last_breach: Whether last ticket breached SLA.
            avg_resolution_time: Average resolution time for customer.

        Returns:
            Breach probability (0-1).
        """
        base_prob = 0.2

        # Category impact
        category_weights = {
            "security": 0.15,
            "bug": 0.12,
            "technical": 0.10,
            "integration": 0.08,
            "billing": 0.05,
            "account": 0.05,
            "feature_request": -0.05,
            "general": -0.03,
        }
        base_prob += category_weights.get(category, 0)

        # Tier impact (higher tiers have stricter SLAs)
        tier_weights = {"platinum": 0.15, "gold": 0.10, "silver": 0.05, "bronze": -0.05}
        base_prob += tier_weights.get(tier, 0)

        # Time open impact (longer open = higher breach risk)
        if time_open_minutes > 240:  # Over 4 hours
            base_prob += 0.20
        elif time_open_minutes > 120:  # Over 2 hours
            base_prob += 0.10
        elif time_open_minutes > 60:  # Over 1 hour
            base_prob += 0.05

        # High ticket volume customers are more likely to breach
        if ticket_count_30d > 10:
            base_prob += 0.10
        elif ticket_count_30d > 5:
            base_prob += 0.05

        # Previous breach is a strong indicator
        if last_breach:
            base_prob += 0.15

        # High avg resolution time indicates complex issues
        if avg_resolution_time > 300:  # Over 5 hours
            base_prob += 0.10
        elif avg_resolution_time > 180:  # Over 3 hours
            base_prob += 0.05

        # Add some noise
        base_prob += np.random.normal(0, 0.05)

        return max(0, min(1, base_prob))

    def _calculate_escalation_probability(
        self,
        category: str,
        tier: str,
        time_open_minutes: int,
        breach_prob: float,
    ) -> float:
        """Calculate probability of escalation needed.

        Args:
            category: Ticket category.
            tier: Customer tier.
            time_open_minutes: Time ticket has been open.
            breach_prob: Already calculated breach probability.

        Returns:
            Escalation probability (0-1).
        """
        base_prob = 0.15

        # Category impact
        category_weights = {
            "security": 0.25,
            "bug": 0.15,
            "technical": 0.10,
            "integration": 0.08,
            "billing": 0.03,
            "account": 0.05,
            "feature_request": -0.05,
            "general": -0.08,
        }
        base_prob += category_weights.get(category, 0)

        # Tier impact (higher tiers escalate more)
        tier_weights = {"platinum": 0.20, "gold": 0.12, "silver": 0.05, "bronze": -0.03}
        base_prob += tier_weights.get(tier, 0)

        # Correlation with breach probability
        base_prob += breach_prob * 0.3

        # Time open impact
        if time_open_minutes > 180:
            base_prob += 0.15
        elif time_open_minutes > 60:
            base_prob += 0.05

        # Add noise
        base_prob += np.random.normal(0, 0.05)

        return max(0, min(1, base_prob))

    def generate_dataset(
        self,
        n_samples: int = 20000,
        start_date: Optional[datetime] = None,
    ) -> pd.DataFrame:
        """Generate a synthetic dataset of tickets.

        Args:
            n_samples: Number of samples to generate.
            start_date: Start date for ticket creation (defaults to 90 days ago).

        Returns:
            DataFrame with synthetic ticket data.
        """
        if start_date is None:
            start_date = datetime.utcnow() - timedelta(days=90)

        data = []
        customer_ids = [f"CUST_{i:05d}" for i in range(1, n_samples // 10 + 1)]

        # Track customer history for realistic features
        customer_history: dict = {cid: {"tickets": [], "breaches": 0} for cid in customer_ids}

        for i in range(n_samples):
            # Select customer (with some having more tickets)
            if random.random() < 0.3:  # 30% of tickets from repeat customers
                customer_id = random.choice(customer_ids[:len(customer_ids) // 5])
            else:
                customer_id = random.choice(customer_ids)

            # Generate features
            category = random.choice(self.CATEGORIES)

            # Tier distribution (more bronze, fewer platinum)
            tier_weights = [0.4, 0.3, 0.2, 0.1]
            tier = random.choices(self.TIERS, weights=tier_weights)[0]

            # Create timestamp (newer tickets more likely)
            days_ago = int(np.random.exponential(scale=30))
            days_ago = min(days_ago, 90)
            created_at = start_date + timedelta(
                days=days_ago,
                hours=random.randint(0, 23),
                minutes=random.randint(0, 59),
            )

            # Time open (exponential distribution)
            time_open_minutes = int(np.random.exponential(scale=120))
            time_open_minutes = min(time_open_minutes, 1440)  # Cap at 24 hours

            # Customer history features
            history = customer_history[customer_id]
            recent_tickets = [
                t for t in history["tickets"] if (created_at - t["date"]).days <= 30
            ]
            ticket_count_30d = len(recent_tickets)
            last_breach = history["breaches"] > 0 and len(history["tickets"]) > 0
            avg_resolution = (
                np.mean([t["resolution_time"] for t in history["tickets"]])
                if history["tickets"]
                else 0
            )

            # Generate text
            text = self._generate_text(category)

            # Calculate probabilities
            breach_prob = self._calculate_breach_probability(
                category,
                tier,
                time_open_minutes,
                ticket_count_30d,
                last_breach,
                avg_resolution,
            )

            escalation_prob = self._calculate_escalation_probability(
                category, tier, time_open_minutes, breach_prob
            )

            # Generate labels (with some noise)
            breach_sla = 1 if random.random() < breach_prob else 0
            needs_escalation = 1 if random.random() < escalation_prob else 0

            # Resolution time (for history)
            resolution_time = time_open_minutes + int(np.random.exponential(scale=60))

            # Update customer history
            history["tickets"].append(
                {"date": created_at, "resolution_time": resolution_time, "breach": breach_sla}
            )
            if breach_sla:
                history["breaches"] += 1

            data.append(
                {
                    "customer_id": customer_id,
                    "category": category,
                    "customer_tier": tier,
                    "text": text,
                    "created_at": created_at,
                    "time_open_minutes": time_open_minutes,
                    "ticket_count_30d": ticket_count_30d,
                    "last_breach_flag": int(last_breach),
                    "avg_resolution_time_minutes": avg_resolution,
                    "breach_sla": breach_sla,
                    "needs_escalation": needs_escalation,
                }
            )

        return pd.DataFrame(data)

    def save_dataset(self, df: pd.DataFrame, filepath: str) -> None:
        """Save dataset to CSV file.

        Args:
            df: DataFrame to save.
            filepath: Output file path.
        """
        df.to_csv(filepath, index=False)

    def load_dataset(self, filepath: str) -> pd.DataFrame:
        """Load dataset from CSV file.

        Args:
            filepath: Input file path.

        Returns:
            Loaded DataFrame.
        """
        return pd.read_csv(filepath, parse_dates=["created_at"])
