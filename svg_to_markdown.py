#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SVG Mindmap to Markdown Converter

This script converts an SVG mindmap from mind.html to a Markdown file
with proper hierarchical structure.
"""

import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from typing import Dict, List, Tuple, Optional


class Node:
    """Represents a mindmap node with position and text."""
    
    def __init__(self, x: float, y: float, text: str, color: str = ""):
        self.x = x
        self.y = y
        self.text = text
        self.color = color
        self.children: List['Node'] = []
        self.level = 0
        self.rect_width = 0
        self.rect_x = 0
    
    def __repr__(self):
        return f"Node({self.text!r}, pos=({self.x}, {self.y}), level={self.level})"


class SVGMindmapParser:
    """Parser for SVG mindmap structure."""
    
    def __init__(self, svg_content: str):
        self.svg_content = svg_content
        self.nodes: Dict[Tuple[float, float], Node] = {}
        self.edges: List[Tuple[Tuple[float, float], Tuple[float, float]]] = []
        self.root: Optional[Node] = None
    
    def parse(self):
        """Parse the SVG content and build the node tree."""
        try:
            root = ET.fromstring(self.svg_content)
        except ET.ParseError:
            # Try wrapping in a root element
            root = ET.fromstring(f"<svg>{self.svg_content}</svg>")
        
        # Extract all nodes
        self._extract_nodes(root)
        
        # Extract all edges (connections)
        self._extract_edges(root)
        
        # Build tree structure
        self._build_tree()
        
    def _extract_nodes(self, root):
        """Extract all nodes with their positions and text content."""
        # Find all g elements with class="node"
        for g_elem in root.iter():
            if g_elem.tag.endswith('g') and g_elem.get('class') == 'node':
                transform = g_elem.get('transform', '')
                x, y = self._parse_translate(transform)
                
                # Find text element and rect dimensions
                text = ""
                color = ""
                rect_width = 0
                rect_x = 0
                for child in g_elem:
                    if child.tag.endswith('text') and child.get('class') == 'node-name':
                        text = child.text or ""
                    elif child.tag.endswith('rect'):
                        fill_style = child.get('style', '')
                        color = self._extract_color(fill_style)
                        try:
                            rect_width = float(child.get('width', 0))
                            rect_x = float(child.get('x', 0))
                        except ValueError:
                            pass
                
                if text:
                    node = Node(x, y, text, color)
                    node.rect_width = rect_width
                    node.rect_x = rect_x
                    self.nodes[(x, y)] = node
    
    def _extract_edges(self, root):
        """Extract all edges (parent-child relationships) from path elements."""
        for path_elem in root.iter():
            if path_elem.tag.endswith('path') and path_elem.get('class') == 'link':
                d = path_elem.get('d', '')
                start, end = self._parse_path(d)
                if start and end:
                    self.edges.append((start, end))
    
    def _parse_translate(self, transform: str) -> Tuple[float, float]:
        """Parse translate(x, y) from transform attribute."""
        match = re.search(r'translate\(([-\d.]+),\s*([-\d.]+)\)', transform)
        if match:
            return float(match.group(1)), float(match.group(2))
        return 0.0, 0.0
    
    def _extract_color(self, style: str) -> str:
        """Extract fill color from style attribute."""
        match = re.search(r'fill:\s*rgb\(([\d,\s]+)\)', style)
        if match:
            return match.group(1)
        return ""
    
    def _parse_path(self, d: str) -> Tuple[Optional[Tuple[float, float]], Optional[Tuple[float, float]]]:
        """
        Parse path d attribute to extract start and end points.
        Format: M x1 y1 C x2 y2, x3 y3, x4 y4
        """
        # Remove extra whitespace and newlines
        d = ' '.join(d.split())
        
        # Extract M (move to) command - starting point
        m_match = re.search(r'M\s+([-\d.]+)\s+([-\d.]+)', d)
        if not m_match:
            return None, None
        start_x, start_y = float(m_match.group(1)), float(m_match.group(2))
        
        # Extract the last coordinate from C (curve) command - ending point
        # Find all numbers after C
        c_match = re.search(r'C\s+([-\d.,\s]+)', d)
        if not c_match:
            return None, None
        
        coords_str = c_match.group(1)
        # Find all numbers
        coords = re.findall(r'[-\d.]+', coords_str)
        if len(coords) >= 6:
            # Last two coordinates are the end point
            end_x, end_y = float(coords[-2]), float(coords[-1])
            return (start_x, start_y), (end_x, end_y)
        
        return None, None
    
    def _find_closest_node(self, x: float, y: float, tolerance: float = 50.0) -> Optional[Tuple[float, float]]:
        """
        Find the closest node to given coordinates.
        Connection points are typically on the edges of nodes, so we check if
        the point is within the node's bounding box or near it.
        """
        closest = None
        min_dist = float('inf')
        
        for node_pos, node in self.nodes.items():
            nx, ny = node_pos
            
            # Calculate node bounding box
            left = nx + node.rect_x
            right = nx + node.rect_x + node.rect_width
            top = ny - 30  # Approximate height/2
            bottom = ny + 30  # Approximate height/2
            
            # Check if point is within or near the bounding box
            if left - tolerance <= x <= right + tolerance and top - tolerance <= y <= bottom + tolerance:
                # Calculate distance from node center
                dist = ((nx - x) ** 2 + (ny - y) ** 2) ** 0.5
                if dist < min_dist:
                    min_dist = dist
                    closest = node_pos
        
        return closest
    
    def _build_tree(self):
        """Build tree structure from nodes and edges."""
        # Create adjacency list
        children_map = defaultdict(list)
        parent_map = {}
        
        for start_pos, end_pos in self.edges:
            # Find actual nodes closest to these positions
            start_node_pos = self._find_closest_node(start_pos[0], start_pos[1])
            end_node_pos = self._find_closest_node(end_pos[0], end_pos[1])
            
            if start_node_pos and end_node_pos:
                children_map[start_node_pos].append(end_node_pos)
                parent_map[end_node_pos] = start_node_pos
        
        # Find root node (node with no parent)
        root_candidates = []
        for node_pos in self.nodes.keys():
            if node_pos not in parent_map:
                root_candidates.append(node_pos)
        
        # Choose root - typically the node closest to (0, 0) or leftmost
        if root_candidates:
            self.root = self.nodes[min(root_candidates, key=lambda pos: abs(pos[0]))]
        elif self.nodes:
            # Fallback: choose the leftmost node
            leftmost_pos = min(self.nodes.keys(), key=lambda pos: pos[0])
            self.root = self.nodes[leftmost_pos]
        
        # Build tree from root
        if self.root:
            self._assign_children(self.root, children_map, visited=set())
            self._assign_levels(self.root, 0)
    
    def _assign_children(self, node: Node, children_map: Dict, visited: set):
        """Recursively assign children to nodes."""
        node_pos = (node.x, node.y)
        if node_pos in visited:
            return
        visited.add(node_pos)
        
        child_positions = children_map.get(node_pos, [])
        # Sort children by y-coordinate (top to bottom)
        child_positions.sort(key=lambda pos: pos[1])
        
        for child_pos in child_positions:
            if child_pos not in visited:
                child_node = self.nodes[child_pos]
                node.children.append(child_node)
                self._assign_children(child_node, children_map, visited)
    
    def _assign_levels(self, node: Node, level: int):
        """Recursively assign hierarchy levels to nodes."""
        node.level = level
        for child in node.children:
            self._assign_levels(child, level + 1)


class MarkdownConverter:
    """Convert mindmap tree to Markdown format."""
    
    def __init__(self, root: Optional[Node], use_headers: bool = True):
        self.root = root
        self.use_headers = use_headers
    
    def convert(self) -> str:
        """Convert the tree to Markdown format."""
        if not self.root:
            return "# Empty Mindmap\n"
        
        lines = []
        self._convert_node(self.root, lines)
        return "\n".join(lines)
    
    def _convert_node(self, node: Node, lines: List[str], parent_is_root: bool = True):
        """Recursively convert nodes to Markdown."""
        if self.use_headers:
            # Use header format (# ## ### ...)
            # Limit to 6 levels of headers
            level = min(node.level + 1, 6)
            prefix = "#" * level
            lines.append(f"{prefix} {node.text}")
        else:
            # Use list format with indentation
            indent = "  " * node.level
            if node.level == 0:
                lines.append(f"# {node.text}")
            else:
                lines.append(f"{indent}- {node.text}")
        
        # Process children
        for child in node.children:
            self._convert_node(child, lines, parent_is_root=False)


def main():
    """Main conversion function."""
    import sys
    import argparse
    
    parser_arg = argparse.ArgumentParser(
        description='Convert SVG mindmap from mind.html to Markdown format',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                          # Convert to both formats
  %(prog)s -i input.html            # Specify input file
  %(prog)s -o output.md             # Specify output file
  %(prog)s --format headers         # Only generate header format
  %(prog)s --format list            # Only generate list format
        """
    )
    
    parser_arg.add_argument('-i', '--input', default='mind.html',
                           help='Input HTML file (default: mind.html)')
    parser_arg.add_argument('-o', '--output', default='mindmap.md',
                           help='Output Markdown file (default: mindmap.md)')
    parser_arg.add_argument('-f', '--format', choices=['headers', 'list', 'both'],
                           default='both',
                           help='Output format (default: both)')
    parser_arg.add_argument('-v', '--verbose', action='store_true',
                           help='Verbose output')
    
    args = parser_arg.parse_args()
    
    # Read the HTML file
    try:
        with open(args.input, 'r', encoding='utf-8') as f:
            content = f.read()
    except FileNotFoundError:
        print(f"Error: {args.input} not found")
        sys.exit(1)
    
    # Extract SVG content
    svg_match = re.search(r'<svg[^>]*>.*</svg>', content, re.DOTALL)
    if not svg_match:
        print(f"Error: No SVG content found in {args.input}")
        sys.exit(1)
    
    svg_content = svg_match.group(0)
    
    if args.verbose:
        print("Parsing SVG mindmap...")
    
    parser = SVGMindmapParser(svg_content)
    parser.parse()
    
    if args.verbose:
        print(f"Found {len(parser.nodes)} nodes")
        print(f"Found {len(parser.edges)} connections")
        if parser.root:
            print(f"Root node: {parser.root.text}")
    
    if args.verbose:
        print("\nConverting to Markdown...")
    
    # Generate output based on format selection
    if args.format in ['headers', 'both']:
        converter = MarkdownConverter(parser.root, use_headers=True)
        markdown_content = converter.convert()
        
        output_file = args.output if args.format == 'headers' else args.output
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(markdown_content)
        
        print(f"✓ Header format saved to {output_file}")
    
    if args.format in ['list', 'both']:
        converter_list = MarkdownConverter(parser.root, use_headers=False)
        markdown_list_content = converter_list.convert()
        
        if args.format == 'list':
            output_file = args.output
        else:
            # For 'both', create a separate file
            base_name = args.output.rsplit('.', 1)[0]
            output_file = f"{base_name}_list.md"
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(markdown_list_content)
        
        print(f"✓ List format saved to {output_file}")
    
    if args.verbose:
        print("\nConversion complete!")


if __name__ == "__main__":
    main()
