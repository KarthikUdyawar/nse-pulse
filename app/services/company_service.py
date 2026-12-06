"""Company identification service."""
from __future__ import annotations

import logging
import re
from typing import Optional

from sqlalchemy.orm import Session

from app.models import ArticleEntity, Company, NewsArticle

logger = logging.getLogger(__name__)


class CompanyService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self._cache: Optional[list[Company]] = None

    def _load_companies(self) -> list[Company]:
        if self._cache is None:
            self._cache = self.session.query(Company).all()
        return self._cache

    def identify(self, article: NewsArticle) -> list[tuple[Company, float]]:
        """Return list of (company, confidence) matched in the article text."""
        text = f"{article.title} {article.description or ''}".upper()
        matches: list[tuple[Company, float]] = []
        for company in self._load_companies():
            conf = 0.0
            # Symbol match (high confidence)
            if company.symbol and re.search(rf"\b{re.escape(company.symbol.upper())}\b", text):
                conf = max(conf, 0.95)
            # Name match
            if company.name and company.name.upper() in text:
                conf = max(conf, 0.9)
            # Alias match
            aliases = company.aliases or []
            for alias in aliases:
                if alias and str(alias).upper() in text:
                    conf = max(conf, 0.8)
            if conf > 0.5:
                matches.append((company, conf))
        return matches

    def link_entities(self, article: NewsArticle) -> int:
        """Identify and persist article-company relationships. Returns count linked."""
        matches = self.identify(article)
        count = 0
        for company, conf in matches:
            existing = (
                self.session.query(ArticleEntity)
                .filter_by(article_id=article.id, company_id=company.id)
                .first()
            )
            if not existing:
                self.session.add(
                    ArticleEntity(article_id=article.id, company_id=company.id, confidence=conf)
                )
                count += 1
        return count
