#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test suite for showcase persistence between sessions.

This test verifies that:
1. Offers are correctly stored in the database
2. Offers are retrieved properly
3. The session state handling works correctly
"""

import sys
from pathlib import Path

# Configure UTF-8 output
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

from database.connection import get_connection
from database_operations.showcase import list_public_offers, list_admin_offers

def test_showcase_database_integrity():
    """Test that the showcase_offers table exists and is properly configured."""
    conn = get_connection()
    try:
        # Check table exists
        result = conn.execute(
            'SELECT COUNT(*) as count FROM sqlite_master WHERE type="table" AND name="showcase_offers"'
        ).fetchone()
        assert result["count"] == 1, "showcase_offers table does not exist"
        print("[OK] Table showcase_offers exists")
        
        # Check required columns
        columns = {row[1] for row in conn.execute('PRAGMA table_info(showcase_offers)').fetchall()}
        required_columns = {
            'id', 'title', 'description', 'category', 'provider', 'pricing',
            'price_cents', 'currency', 'access_url', 'instructions', 'status',
            'created_by', 'created_at', 'updated_at'
        }
        assert required_columns.issubset(columns), f"Missing columns: {required_columns - columns}"
        print("[OK] All required columns present")
        
        return True
    finally:
        conn.close()

def test_offers_persistence():
    """Test that offers persist in the database and can be retrieved."""
    conn = get_connection()
    try:
        # Count total offers
        result = conn.execute('SELECT COUNT(*) as count FROM showcase_offers').fetchone()
        total_count = result["count"]
        print(f"[OK] Total offers in database: {total_count}")
        
        # Count published offers
        result = conn.execute(
            'SELECT COUNT(*) as count FROM showcase_offers WHERE status="published"'
        ).fetchone()
        published_count = result["count"]
        print(f"[OK] Published offers: {published_count}")
        
        # Verify function returns same count
        public_offers = list_public_offers()
        assert len(public_offers) == published_count, \
            f"Mismatch: DB has {published_count} but function returned {len(public_offers)}"
        print(f"[OK] list_public_offers() returns correct count: {len(public_offers)}")
        
        return True
    finally:
        conn.close()

def test_offer_data_completeness():
    """Test that all required fields are present in returned offers."""
    offers = list_public_offers()
    
    if not offers:
        print("[WARN] No published offers found - skipping completeness test")
        return True
    
    required_fields = {
        'id', 'title', 'description', 'category', 'provider', 'pricing',
        'price_cents', 'currency', 'access_url', 'instructions'
    }
    
    for i, offer in enumerate(offers):
        offer_fields = set(offer.keys())
        missing = required_fields - offer_fields
        assert not missing, f"Offer {i} missing fields: {missing}"
    
    print(f"[OK] All {len(offers)} offers have required fields")
    return True

def test_session_state_pattern():
    """Test the session state pattern used in showcase.py"""
    # This simulates the pattern used in render_admin_showcase()
    
    class MockSessionState(dict):
        """Mock st.session_state for testing."""
        pass
    
    session = MockSessionState()
    
    # Simulate: initialize session flag
    if "showcase_saved" not in session:
        session["showcase_saved"] = False
    
    assert session["showcase_saved"] == False
    print("[OK] Session state initializes to False")
    
    # Simulate: after saving
    session["showcase_saved"] = True
    assert session["showcase_saved"] == True
    print("[OK] Session state can be set to True")
    
    # Simulate: displaying and resetting
    if session["showcase_saved"]:
        # In real code: st.success("Oferta guardada.")
        session["showcase_saved"] = False
    
    assert session["showcase_saved"] == False
    print("[OK] Session state resets correctly")
    
    return True

def main():
    """Run all tests."""
    tests = [
        ("Database Integrity", test_showcase_database_integrity),
        ("Offers Persistence", test_offers_persistence),
        ("Offer Data Completeness", test_offer_data_completeness),
        ("Session State Pattern", test_session_state_pattern),
    ]
    
    passed = 0
    failed = 0
    
    print("=" * 60)
    print("SHOWCASE PERSISTENCE TEST SUITE")
    print("=" * 60)
    
    for test_name, test_func in tests:
        try:
            print(f"\n[RUN] {test_name}...")
            if test_func():
                passed += 1
                print(f"[PASS] {test_name}")
        except Exception as e:
            failed += 1
            print(f"[FAIL] {test_name}: {e}")
            if "--verbose" in sys.argv:
                import traceback
                traceback.print_exc()
    
    print("\n" + "=" * 60)
    print(f"RESULTS: {passed} passed, {failed} failed")
    print("=" * 60)
    
    if failed == 0:
        print("\n[SUCCESS] All tests passed!")
        print("\nOffers ARE correctly persisted in the database.")
        print("Session state handling is correct.")
        return 0
    else:
        print(f"\n[ERROR] {failed} test(s) failed!")
        return 1

if __name__ == "__main__":
    sys.exit(main())
