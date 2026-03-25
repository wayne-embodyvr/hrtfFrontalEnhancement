"""
SOFA Bundle Reader
==================

This module provides functionality to read and extract files from a
custom SOFA bundle container format.

Usage
-----

  # Show bundle metadata (file count, offsets, sizes):
  python sofa_bundle_read.py path/to/bundle.dat --info

  # Extract all files (with decryption):
  python sofa_bundle_read.py path/to/bundle.dat -u <user_id> -o output_dir/

  # Extract all files (no encryption):
  python sofa_bundle_read.py path/to/bundle.dat -u none -o output_dir/

  # Extract a single file by index (0-based):
  python sofa_bundle_read.py path/to/bundle.dat -n 0 -u <user_id> -o output_dir/

  # Use in-script defaults (edit DEFAULT_* constants at bottom of file):
  python sofa_bundle_read.py

File Format Overview
--------------------

Binary layout (little-endian):

GLOBAL HEADER (16 bytes total)
--------------------------------
MAGIC        : 8 bytes  (ASCII identifier, e.g., "EMBSBNDL")
VERSION      : 4 bytes  (uint32)
NUM_FILES    : 4 bytes  (uint32)

INDEX TABLE (16 bytes per file)
--------------------------------
Repeated NUM_FILES times:
DATA_OFFSET  : 8 bytes  (uint64) - absolute file offset
DATA_LENGTH  : 8 bytes  (uint64) - size in bytes

DATA SECTION
--------------------------------
Raw SOFA files stored sequentially.

Design Notes
------------
- Offsets are absolute from the beginning of the bundle file.
- All integers are little-endian.
- Index table allows O(1) random access to any bundled SOFA file.
- No compression is applied.
- Optional AES-256-GCM encryption per file (v0 scheme).
- Version field enables forward compatibility.

Provided Functions
------------------
read_index(bundle_path)
    Reads header + index metadata without loading file contents.

extract_file(bundle_path, file_number, output_path, user_id=None)
    Extracts a single SOFA file by index. Decrypts if user_id is provided.

extract_all(bundle_path, output_dir, user_id=None)
    Extracts all bundled SOFA files into a directory. Decrypts if user_id is provided.
"""

import struct
from pathlib import Path
from Cryptodome.Cipher import AES
from Cryptodome.Hash import SHA256

MAGIC = b"EMBSBNDL"
VERSION = 1

HEADER_FORMAT = "<8sII"     # magic, version, num_files
INDEX_FORMAT = "<QQ"        # offset, length

HEADER_SIZE = struct.calcsize(HEADER_FORMAT)
INDEX_SIZE = struct.calcsize(INDEX_FORMAT)

NONCE_SIZE = 12   # AES-GCM 96-bit nonce
TAG_SIZE = 16     # AES-GCM 128-bit tag


def _derive_key(user_id):
    """Derive AES-256 key from user_id using v0 scheme:
    Key = SHA256( lowercase( SHA256(user_id) ) * 2 )
    """
    h1 = SHA256.new(user_id.encode("utf-8")).digest()
    h1_lower = h1.lower()
    return SHA256.new(h1_lower + h1_lower).digest()


def _decrypt_data(data, key):
    """Decrypt AES-GCM payload: NONCE (12) + CIPHERTEXT + TAG (16)."""
    nonce = data[:NONCE_SIZE]
    tag = data[-TAG_SIZE:]
    ciphertext = data[NONCE_SIZE:-TAG_SIZE]

    cipher = AES.new(key, AES.MODE_GCM, nonce=nonce, mac_len=TAG_SIZE)
    return cipher.decrypt_and_verify(ciphertext, tag)


def read_index(bundle_path):
    with open(bundle_path, "rb") as f:
        header_data = f.read(HEADER_SIZE)
        magic, version, num_files = struct.unpack(HEADER_FORMAT, header_data)

        if magic != MAGIC:
            raise ValueError("Invalid file format")

        index = []
        for _ in range(num_files):
            entry_data = f.read(INDEX_SIZE)
            offset, length = struct.unpack(INDEX_FORMAT, entry_data)
            index.append((offset, length))

    return {
        "version": version,
        "num_files": num_files,
        "index": index
    }


def extract_file(bundle_path, file_number, output_path, user_id=None):
    info = read_index(bundle_path)

    if file_number >= info["num_files"]:
        raise IndexError("File number out of range")

    offset, length = info["index"][file_number]

    with open(bundle_path, "rb") as f:
        f.seek(offset)
        data = f.read(length)

    if user_id is not None:
        key = _derive_key(user_id)
        data = _decrypt_data(data, key)

    with open(output_path, "wb") as out:
        out.write(data)


def extract_all(bundle_path, output_dir, user_id=None):
    info = read_index(bundle_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    key = _derive_key(user_id) if user_id is not None else None

    with open(bundle_path, "rb") as f:
        for i, (offset, length) in enumerate(info["index"]):
            f.seek(offset)
            data = f.read(length)

            if key is not None:
                data = _decrypt_data(data, key)

            out_path = output_dir / f"sofa_{i+1}.sofa"
            with open(out_path, "wb") as out:
                out.write(data)


if __name__ == "__main__":
    import argparse

    # ── In-script defaults (edit these directly if not using CLI args) ──
    DEFAULT_USER_ID = 'fs_17march_01_codiw_bundle_emb'
    DEFAULT_BUNDLE  = 'fs_17march_01_codiw_bundle_emb/superhrtf.dat'
    DEFAULT_OUTPUT  = 'fs_17march_01_codiw_bundle_emb'

    parser = argparse.ArgumentParser(description="Read and extract files from a SOFA bundle.")
    parser.add_argument("bundle", nargs="?", default=DEFAULT_BUNDLE, help="Path to the .dat bundle file")
    parser.add_argument("-o", "--output", default=DEFAULT_OUTPUT, help="Output directory for extracted SOFA files")
    parser.add_argument("-u", "--user-id", default=DEFAULT_USER_ID, help="User ID for AES-GCM decryption (pass 'none' to skip)")
    parser.add_argument("-n", "--file-number", type=int, default=None, help="Extract a single file by index (0-based). Omit to extract all.")
    parser.add_argument("--info", action="store_true", help="Print bundle metadata and exit")

    args = parser.parse_args()

    uid = None if args.user_id.lower() == "none" else args.user_id

    if args.info:
        info = read_index(args.bundle)
        print(f"Version:  {info['version']}")
        print(f"Files:    {info['num_files']}")
        for i, (offset, length) in enumerate(info["index"]):
            print(f"  [{i}] offset={offset}  length={length}")
    elif args.file_number is not None:
        out_path = Path(args.output) / f"sofa_{args.file_number + 1}.sofa"
        extract_file(args.bundle, args.file_number, out_path, user_id=uid)
        print(f"Extracted file {args.file_number} -> {out_path}")
    else:
        extract_all(args.bundle, args.output, user_id=uid)
        info = read_index(args.bundle)
        print(f"Extracted {info['num_files']} files -> {args.output}")
