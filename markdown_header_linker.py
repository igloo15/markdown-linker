#!/usr/bin/env python3
"""
Markdown Header Linker
Parses markdown files, extracts headers, and converts matching text into links to those headers.
"""

import re
import os
from pathlib import Path
from typing import Dict, List, Tuple, Set
import argparse


def extract_headers(content: str) -> Dict[str, str]:
    """
    Extract all headers from markdown content.
    Returns a dictionary mapping header text to anchor links.
    """
    headers = {}
    # Match markdown headers (# Header, ## Header, etc.)
    header_pattern = r'^(#{1,6})\s+(.+)$'
    
    for match in re.finditer(header_pattern, content, re.MULTILINE):
        header_text = match.group(2).strip()
        # Create GitHub-style anchor (lowercase, spaces to hyphens, remove special chars)
        anchor = create_anchor(header_text)
        headers[header_text] = anchor
    
    return headers


def create_anchor(header_text: str) -> str:
    """
    Create a GitHub-style anchor from header text.
    - Convert to lowercase
    - Replace spaces with hyphens
    - Remove special characters except hyphens and underscores
    """
    anchor = header_text.lower()
    # Replace spaces with hyphens
    anchor = re.sub(r'\s+', '-', anchor)
    # Remove special characters except hyphens and underscores
    anchor = re.sub(r'[^\w\-]', '', anchor)
    # Remove multiple consecutive hyphens
    anchor = re.sub(r'-+', '-', anchor)
    # Remove leading/trailing hyphens
    anchor = anchor.strip('-')
    return anchor


def find_and_replace_text(content: str, headers: Dict[str, str], 
                          case_sensitive: bool = False,
                          whole_words_only: bool = True) -> str:
    """
    Find text matching headers and convert to markdown links.
    
    Args:
        content: The markdown content
        headers: Dictionary of header text to anchors
        case_sensitive: Whether to match case-sensitively
        whole_words_only: Whether to match whole words only
    """
    # Sort headers by length (longest first) to match longer phrases first
    sorted_headers = sorted(headers.items(), key=lambda x: len(x[0]), reverse=True)
    
    modified_content = content
    
    for header_text, anchor in sorted_headers:
        # Skip very short headers to avoid over-matching
        if len(header_text) < 3:
            continue
        
        # Escape special regex characters in header text
        escaped_header = re.escape(header_text)
        
        # Build the pattern
        if whole_words_only:
            pattern = rf'\b({escaped_header})\b'
        else:
            pattern = rf'({escaped_header})'
        
        flags = 0 if case_sensitive else re.IGNORECASE
        
        # Function to replace matches, but skip if already a link or in a header
        def replace_match(match):
            start = match.start()
            end = match.end()
            
            # Check if this match is inside a header line
            line_start = modified_content.rfind('\n', 0, start) + 1
            line_end = modified_content.find('\n', start)
            if line_end == -1:
                line_end = len(modified_content)
            line = modified_content[line_start:line_end]
            
            # Skip if this is a header line
            if re.match(r'^\s*#{1,6}\s+', line):
                return match.group(0)
            
            # Check if already part of a markdown link
            # Look for the nearest [ before this match and ] after
            text_before = modified_content[:start]
            text_after = modified_content[end:]
            
            # Find the last [ before this position
            last_open_bracket = text_before.rfind('[')
            
            # If there's an open bracket before us
            if last_open_bracket != -1:
                # Check if there's a closing bracket with link between that [ and our position
                text_between = modified_content[last_open_bracket:start]
                # If we find '](' between the [ and our position, we're not in a link
                # If we don't find '](' then we might be inside a link text
                if '](' not in text_between:
                    # We're potentially inside link text, check if there's a '](' after us
                    close_bracket_pos = text_after.find('](')
                    if close_bracket_pos != -1:
                        # We're inside a markdown link [text](url)
                        return match.group(0)
            
            # Check if we're inside a URL part of a link (after '](' and before ')')
            last_link_start = text_before.rfind('](')
            if last_link_start != -1:
                last_paren = text_before.rfind(')')
                # If the last ]( is after the last ), we're inside a URL
                if last_paren < last_link_start:
                    next_paren = text_after.find(')')
                    if next_paren != -1:
                        # We're inside the URL part
                        return match.group(0)
            
            # Create the link
            matched_text = match.group(1)
            return f'[{matched_text}]({anchor})'
        
        modified_content = re.sub(pattern, replace_match, modified_content, flags=flags)
    
    return modified_content


def process_file(filepath: Path, case_sensitive: bool = False, 
                whole_words_only: bool = True, 
                cross_file_linking: bool = False,
                all_headers: Dict[str, Tuple[str, str]] = None) -> str:
    """
    Process a single markdown file.
    
    Args:
        filepath: Path to the markdown file
        case_sensitive: Whether to match case-sensitively
        whole_words_only: Whether to match whole words only
        cross_file_linking: Whether to link to headers in other files
        all_headers: Dictionary of all headers across files (header_text -> (anchor, filename))
    
    Returns:
        The processed content
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    if cross_file_linking and all_headers:
        # Use headers from all files
        headers_to_use = {}
        current_filename = filepath.name
        
        for header_text, (anchor, filename) in all_headers.items():
            if filename == current_filename:
                # Same file - use fragment only with #
                headers_to_use[header_text] = f'#{anchor}'
            else:
                # Different file - use relative path with fragment
                headers_to_use[header_text] = f'{filename}#{anchor}'
    else:
        # Use only headers from current file, add # prefix
        headers = extract_headers(content)
        headers_to_use = {text: f'#{anchor}' for text, anchor in headers.items()}
    
    processed_content = find_and_replace_text(content, headers_to_use, 
                                             case_sensitive, whole_words_only)
    
    return processed_content


def get_relative_path(from_file: Path, to_file: Path) -> str:
    """
    Get the relative path from one file to another.
    """
    try:
        rel_path = os.path.relpath(to_file, from_file.parent)
        # Convert Windows backslashes to forward slashes for markdown
        return rel_path.replace('\\', '/')
    except ValueError:
        # Files on different drives (Windows) - use absolute path
        return to_file.as_posix()


def process_directory(directory: Path, pattern: str = '*.md', 
                      case_sensitive: bool = False,
                      whole_words_only: bool = True,
                      cross_file_linking: bool = False,
                      dry_run: bool = False,
                      recursive: bool = False) -> None:
    """
    Process all markdown files in a directory.
    
    Args:
        directory: Directory to process
        pattern: File pattern to match
        case_sensitive: Whether to match case-sensitively
        whole_words_only: Whether to match whole words only
        cross_file_linking: Whether to link to headers in other files
        dry_run: Whether to preview changes without modifying files
        recursive: Whether to process subdirectories recursively
    """
    # Find all matching files
    if recursive:
        files = list(directory.rglob(pattern))
    else:
        files = list(directory.glob(pattern))
    
    if not files:
        print(f"No files matching '{pattern}' found in {directory}")
        return
    
    print(f"Found {len(files)} markdown file(s)")
    
    all_headers = {}
    
    if cross_file_linking:
        # First pass: collect all headers from all files
        print("\nCollecting headers from all files...")
        for filepath in files:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            headers = extract_headers(content)
            for header_text, anchor in headers.items():
                # Store the full path for cross-file linking
                all_headers[header_text] = (anchor, filepath)
        print(f"Collected {len(all_headers)} unique headers")
    
    # Process each file
    for filepath in files:
        # Display relative path from the base directory for clarity
        rel_display = filepath.relative_to(directory)
        print(f"\nProcessing: {rel_display}")
        
        # Prepare headers for this file
        if cross_file_linking and all_headers:
            headers_to_use = {}
            for header_text, (anchor, header_filepath) in all_headers.items():
                if header_filepath == filepath:
                    # Same file - use fragment only
                    headers_to_use[header_text] = f'#{anchor}'
                else:
                    # Different file - use relative path with fragment
                    rel_path = get_relative_path(filepath, header_filepath)
                    headers_to_use[header_text] = f'{rel_path}#{anchor}'
            
            # Process with cross-file headers
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            processed_content = find_and_replace_text(content, headers_to_use, 
                                                     case_sensitive, whole_words_only)
        else:
            # Process with same-file headers only
            processed_content = process_file(filepath, case_sensitive, 
                                            whole_words_only, False, None)
        
        if dry_run:
            print(f"  [DRY RUN] Would update {rel_display}")
        else:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(processed_content)
            print(f"  ✓ Updated {rel_display}")


def main():
    parser = argparse.ArgumentParser(
        description='Parse markdown files and convert text matching headers into links',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process all .md files in current directory
  python markdown_header_linker.py
  
  # Process files in a specific directory
  python markdown_header_linker.py -d /path/to/docs
  
  # Recursively process all subdirectories
  python markdown_header_linker.py -r
  
  # Recursively process with cross-file linking
  python markdown_header_linker.py -r --cross-file
  
  # Enable case-sensitive matching
  python markdown_header_linker.py --case-sensitive
  
  # Dry run (don't modify files)
  python markdown_header_linker.py --dry-run
        """
    )
    
    parser.add_argument('-d', '--directory', type=str, default='.',
                       help='Directory containing markdown files (default: current directory)')
    parser.add_argument('-p', '--pattern', type=str, default='*.md',
                       help='File pattern to match (default: *.md)')
    parser.add_argument('-r', '--recursive', action='store_true',
                       help='Recursively process subdirectories')
    parser.add_argument('--case-sensitive', action='store_true',
                       help='Enable case-sensitive matching')
    parser.add_argument('--match-partial', action='store_true',
                       help='Match partial words (default: whole words only)')
    parser.add_argument('--cross-file', action='store_true',
                       help='Enable cross-file linking (link to headers in other files)')
    parser.add_argument('--dry-run', action='store_true',
                       help='Show what would be changed without modifying files')
    
    args = parser.parse_args()
    
    directory = Path(args.directory)
    
    if not directory.exists():
        print(f"Error: Directory '{directory}' does not exist")
        return
    
    if not directory.is_dir():
        print(f"Error: '{directory}' is not a directory")
        return
    
    whole_words_only = not args.match_partial
    
    print(f"Markdown Header Linker")
    print(f"{'='*50}")
    print(f"Directory: {directory.absolute()}")
    print(f"Pattern: {args.pattern}")
    print(f"Recursive: {args.recursive}")
    print(f"Case sensitive: {args.case_sensitive}")
    print(f"Whole words only: {whole_words_only}")
    print(f"Cross-file linking: {args.cross_file}")
    print(f"Dry run: {args.dry_run}")
    print(f"{'='*50}\n")
    
    process_directory(directory, args.pattern, args.case_sensitive, 
                     whole_words_only, args.cross_file, args.dry_run, args.recursive)
    
    print("\n✓ Done!")


if __name__ == '__main__':
    main()
