import libcst as cst
from libcst.metadata import MetadataWrapper, ParentNodeProvider, PositionProvider


class PythonCodeCollector(cst.CSTVisitor):
    METADATA_DEPENDENCIES = (ParentNodeProvider, PositionProvider)

    def __init__(self):
        self.imports = []
        self.functions = []
        self.api_routes = []
        self.classes = []
        self.class_methods = []
        self.nested_classes = []
        self.globals = []
        self.main_block = {}
        self.class_tree = {}
        self.class_hierarchy = {}  # Store the hierarchical path of each class

    def visit_Import(self, node: cst.Import) -> None:
        parent = self.get_metadata(ParentNodeProvider, node)
        if isinstance(parent, cst.SimpleStatementLine):
            top = self.get_metadata(ParentNodeProvider, parent)
            if isinstance(top, cst.Module):
                self.imports.append(node)

    def visit_ImportFrom(self, node: cst.ImportFrom) -> None:
        parent = self.get_metadata(ParentNodeProvider, node)
        if isinstance(parent, cst.SimpleStatementLine):
            top = self.get_metadata(ParentNodeProvider, parent)
            if isinstance(top, cst.Module):
                self.imports.append(node)

    def visit_FunctionDef(self, node: cst.FunctionDef) -> None:
        parent_class = self._get_enclosing_class(node)
        if parent_class:
            class_name = parent_class.name.value
            self.class_methods.append((class_name, node))
            self.class_tree.setdefault(class_name, {"methods": [], "nested_classes": []})
            self.class_tree[class_name]["methods"].append(node)
        else:
            # Check if it's an API route
            if any(self._is_api_decorator(d) for d in node.decorators):
                self.api_routes.append(node)
            else:
                self.functions.append(node)

    def visit_ClassDef(self, node: cst.ClassDef) -> None:
        parent_class = self._get_enclosing_class(node)
        class_name = node.name.value

        # Create a hierarchical path for this class
        if parent_class:
            parent_name = parent_class.name.value
            # Check if parent already has a path
            if parent_name in self.class_hierarchy:
                # Use parent's path plus this class
                hierarchy_path = self.class_hierarchy[parent_name] + [class_name]
            else:
                # Just parent + this class
                hierarchy_path = [parent_name, class_name]
        else:
            # Top-level class
            hierarchy_path = [class_name]
        
        # Store the hierarchical path
        self.class_hierarchy[class_name] = hierarchy_path

        self.class_tree.setdefault(class_name, {
            "methods": [],
            "nested_classes": [],
            "docstring": None,
            "hierarchy_path": hierarchy_path,
            "parent": parent_class.name.value if parent_class else None
        })

        # Process the class body to find docstring and class attributes
        docstring_node = None
        class_attributes = []
        
        for i, stmt in enumerate(node.body.body):
            # Check if it's a docstring (first statement that's a string expression)
            if i == 0 and isinstance(stmt, cst.SimpleStatementLine) and isinstance(stmt.body[0], cst.Expr) and isinstance(stmt.body[0].value, cst.SimpleString):
                docstring_node = stmt
            # Check if it's a class attribute (self.attr assignment)
            elif isinstance(stmt, cst.SimpleStatementLine) and any(
                isinstance(body_item, (cst.Assign, cst.AnnAssign)) and 
                isinstance(getattr(body_item, "target", None), cst.Attribute) and
                isinstance(getattr(body_item.target, "value", None), cst.Name) and 
                getattr(body_item.target.value, "value", "") == "self"
                for body_item in stmt.body
            ):
                class_attributes.append(stmt)
        
        # Store the docstring and class attributes together in the docstring field
        if docstring_node or class_attributes:
            # Create a custom node that combines docstring and attributes
            combined_nodes = []
            if docstring_node:
                combined_nodes.append(docstring_node)
            combined_nodes.extend(class_attributes)
            
            # Store all nodes in the docstring field - we'll extract the code in extract_code_sections
            self.class_tree[class_name]["docstring"] = (combined_nodes, docstring_node is not None)

        if parent_class:
            parent_name = parent_class.name.value
            self.nested_classes.append((parent_name, node))
            self.class_tree.setdefault(parent_name, {
                "methods": [], 
                "nested_classes": [],
                "hierarchy_path": self.class_hierarchy.get(parent_name, [parent_name]),
                "parent": None
            })
            self.class_tree[parent_name]["nested_classes"].append(node)
        else:
            self.classes.append(node)

    def visit_SimpleStatementLine(self, node: cst.SimpleStatementLine) -> None:
        # must be direct child of module
        parent = self.get_metadata(ParentNodeProvider, node)
        if not isinstance(parent, cst.Module):
            return

        if any(isinstance(elt, (cst.Assign, cst.AnnAssign, cst.Expr)) for elt in node.body):
            self.globals.append(node)



    def visit_If(self, node: cst.If) -> None:
        parent = self.get_metadata(ParentNodeProvider, node)
        if isinstance(parent, cst.Module):
            if (
                isinstance(node.test, cst.Comparison) and
                isinstance(node.test.left, cst.Name) and node.test.left.value == "__name__" and
                len(node.test.comparisons) == 1 and
                isinstance(node.test.comparisons[0].comparator, cst.SimpleString) and
                node.test.comparisons[0].comparator.value.strip('"\'') == "__main__"
            ):
                self.main_block = node

    def _get_enclosing_class(self, node):
        """Safely walk up the parent chain until a ClassDef is found, or None."""
        try:
            current = self.get_metadata(ParentNodeProvider, node)
            while current and not isinstance(current, cst.ClassDef):
                current = self.get_metadata(ParentNodeProvider, current)
            return current if isinstance(current, cst.ClassDef) else None
        except KeyError:
            return None

    def _is_api_decorator(self, deco):
        try:
            if isinstance(deco.decorator, cst.Call) and isinstance(deco.decorator.func, cst.Attribute):
                return deco.decorator.func.attr.value in {
                    "get", "post", "put", "delete", "patch", "options", "head", "trace"
                }
        except Exception:
            return False
        return False

def extract_code_sections(code: str):
    module = cst.parse_module(code)
    wrapper = MetadataWrapper(module)
    collector = PythonCodeCollector()
    wrapper.visit(collector)

    def to_code(node: cst.CSTNode) -> str:
        return module.code_for_node(node)

    # Process the class tree to handle the combined docstring + attributes
    processed_class_tree = {}
    for cls, tree in collector.class_tree.items():
        processed_tree = {
            "methods": [to_code(m) for m in tree.get("methods", [])],
            "nested_classes": [to_code(n) for n in tree.get("nested_classes", [])],
            "hierarchy_path": tree.get("hierarchy_path", [cls]),
            "parent": tree.get("parent", None)
        }
        
        # Process docstring field which may contain combined nodes
        docstring_value = tree.get("docstring")
        if docstring_value:
            if isinstance(docstring_value, tuple):
                nodes, has_actual_docstring = docstring_value
                # Process each node's code and clean up excess newlines
                node_codes = []
                for node in nodes:
                    code = to_code(node)
                    # Remove trailing newlines, we'll add them back in a controlled manner
                    code = code.rstrip('/n')
                    node_codes.append(code)
                
                # Join with exactly one newline between nodes
                combined_code = '/n'.join(node_codes)
                processed_tree["docstring"] = combined_code if combined_code else None
            else:
                # Fallback for old format
                processed_tree["docstring"] = to_code(docstring_value) if docstring_value else None
        else:
            processed_tree["docstring"] = None
            
        processed_class_tree[cls] = processed_tree

    return {
        "imports": [to_code(i) for i in collector.imports],
        "globals": [to_code(g) for g in collector.globals],
        "classes": [to_code(c) for c in collector.classes],
        "nested_classes": [(parent, to_code(c)) for parent, c in collector.nested_classes],
        "functions": [to_code(f) for f in collector.functions],
        "api_routes": [to_code(a) for a in collector.api_routes],
        "class_methods": [(cls, to_code(m)) for cls, m in collector.class_methods],
        "main_block": to_code(collector.main_block) if collector.main_block else None,
        "class_tree": processed_class_tree
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Parse a Python file into code sections.")
    parser.add_argument("filename", help="Path to the Python file to parse.")
    args = parser.parse_args()

    try:
        with open(args.filename, "r", encoding="utf-8") as f:
            code = f.read()
    except FileNotFoundError:
        print(f"Error: File '{args.filename}' not found.")
        exit(1)

    sections = extract_code_sections(code)

    def indent_multiline(text: str, spaces: int = 4):
            indent = " " * spaces
            return "/n".join(f"{indent}{line}" for line in text.strip().splitlines())

    for section, elements in sections.items():
        if isinstance(elements, list):
            print(f"/n--- {section.upper()} ({len(elements)} items) ---")
            for idx, item in enumerate(elements, 1):
                if section in {"nested_classes", "class_methods"} and isinstance(item, tuple):
                    clsname, content = item
                    print(f"/n# {section} {idx}/n{clsname}:")
                    print(content)
                else:
                    print(f"/n# {section} {idx}/n{item}")
        elif isinstance(elements, dict):  # class_tree
            print(f"/n--- {section.upper()} ({len(elements)} items) ---")
            for cls, content in elements.items():
                print(f"/n# CLASS {cls}")
                if content.get("docstring"):
                    print(f"  - Docstring:/n{indent_multiline(content['docstring'], 4)}")

                print(f"  - Methods ({len(content['methods'])})")
                for m in content["methods"]:
                    print(f"    -> {m.strip().splitlines()[0]}")
                print(f"  - Nested Classes ({len(content['nested_classes'])})")
                for n in content["nested_classes"]:
                    print(f"    -> {n.strip().splitlines()[0]}")
        elif isinstance(elements, str):
            print(f"/n--- {section.upper()} (1 item) ---")
            print(f"/n# {section}/n{elements}")
