import math

from wary.features import DIM, feature_strings, fnv1a, vectorize


def test_fnv1a_known_vectors():
    # Published FNV-1a 32-bit test vectors.
    assert fnv1a("") == 0x811C9DC5
    assert fnv1a("a") == 0xE40C292C
    assert fnv1a("foobar") == 0xBF9CF968


def test_feature_kinds():
    feats = feature_strings("verify your account")
    assert "w:verify" in feats
    assert "b:verify your" in feats
    assert "c: v" in feats and "c:count" in feats


def test_vector_is_l2_normalised_and_in_range():
    vec, _ = vectorize("Your parcel is on hold, pay $1.99 now")
    assert all(0 <= k < DIM for k in vec)
    assert math.isclose(math.sqrt(sum(v * v for v in vec.values())), 1.0, rel_tol=1e-9)


def test_empty_message_does_not_crash():
    vec, _ = vectorize("")
    assert len(vec) >= 1  # the padded "  " still yields one char bigram
