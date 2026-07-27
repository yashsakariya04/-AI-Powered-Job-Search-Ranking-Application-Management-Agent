"""
Unit tests for the SHA-256 job fingerprinting / hashing utilities.
"""

import pytest
from app.utils.hashing import compute_job_hash, compute_short_hash


class TestComputeJobHash:
    def test_deterministic(self):
        """Same inputs always produce same hash."""
        h1 = compute_job_hash("Siemens Healthineers", "Biomedical Engineer", "Ahmedabad")
        h2 = compute_job_hash("Siemens Healthineers", "Biomedical Engineer", "Ahmedabad")
        assert h1 == h2

    def test_different_companies_different_hash(self):
        h1 = compute_job_hash("Siemens Healthineers", "Biomedical Engineer", "Ahmedabad")
        h2 = compute_job_hash("Philips India", "Biomedical Engineer", "Ahmedabad")
        assert h1 != h2

    def test_different_titles_different_hash(self):
        h1 = compute_job_hash("Siemens", "Biomedical Engineer", "Ahmedabad")
        h2 = compute_job_hash("Siemens", "Clinical Engineer", "Ahmedabad")
        assert h1 != h2

    def test_different_cities_different_hash(self):
        h1 = compute_job_hash("Siemens", "Biomedical Engineer", "Ahmedabad")
        h2 = compute_job_hash("Siemens", "Biomedical Engineer", "Mumbai")
        assert h1 != h2

    def test_case_insensitive_company(self):
        """Hashing must normalize case so SIEMENS == siemens."""
        h1 = compute_job_hash("SIEMENS HEALTHINEERS", "Biomedical Engineer", "Ahmedabad")
        h2 = compute_job_hash("siemens healthineers", "Biomedical Engineer", "Ahmedabad")
        assert h1 == h2

    def test_strips_pvt_ltd_for_same_hash(self):
        """
        Same company with and without 'Pvt Ltd' should produce the same hash.
        This is the key deduplication requirement.
        """
        h1 = compute_job_hash("Siemens Healthineers Pvt Ltd", "Biomedical Engineer", "Ahmedabad")
        h2 = compute_job_hash("Siemens Healthineers", "Biomedical Engineer", "Ahmedabad")
        assert h1 == h2, "Company normalization must strip Pvt Ltd for dedup"

    def test_noise_words_stripped_from_title(self):
        """
        'URGENT HIRING: Biomedical Engineer' and 'Biomedical Engineer'
        should produce the same hash.
        """
        h1 = compute_job_hash("Siemens", "URGENT HIRING: Biomedical Engineer", "Ahmedabad")
        h2 = compute_job_hash("Siemens", "Biomedical Engineer", "Ahmedabad")
        assert h1 == h2, "Title normalization must strip noise words for dedup"

    def test_ahmedabad_alias_same_hash(self):
        """
        Ahmedabad and Amdavad (alias) should produce the same hash.
        """
        h1 = compute_job_hash("Siemens", "Biomedical Engineer", "Ahmedabad, Gujarat")
        h2 = compute_job_hash("Siemens", "Biomedical Engineer", "Amdavad")
        assert h1 == h2, "City aliasing must produce same hash for dedup"

    def test_hash_length(self):
        h = compute_job_hash("Company", "Role", "City")
        assert len(h) == 64  # SHA-256 hex digest is always 64 chars

    def test_hash_is_hex(self):
        h = compute_job_hash("Company", "Role", "City")
        int(h, 16)  # Will raise ValueError if not valid hex

    def test_with_posted_date(self):
        """Including a date in hash makes it date-specific."""
        h1 = compute_job_hash("Company", "Role", "City", "2024-01-01")
        h2 = compute_job_hash("Company", "Role", "City", "2024-01-02")
        assert h1 != h2

    def test_without_date_matches_across_dates(self):
        """Without date, same job posted on different days is same hash."""
        h1 = compute_job_hash("Company", "Role", "City")
        h2 = compute_job_hash("Company", "Role", "City")
        assert h1 == h2


class TestComputeShortHash:
    def test_default_length(self):
        full = compute_job_hash("Company", "Role", "City")
        short = compute_short_hash(full)
        assert len(short) == 12

    def test_custom_length(self):
        full = compute_job_hash("Company", "Role", "City")
        short = compute_short_hash(full, length=8)
        assert len(short) == 8

    def test_is_prefix_of_full(self):
        full = compute_job_hash("Company", "Role", "City")
        short = compute_short_hash(full, 12)
        assert full.startswith(short)
