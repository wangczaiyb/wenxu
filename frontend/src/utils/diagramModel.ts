/** Vue Flow uses relative child coordinates; saved/exported graphs use absolute coordinates. */
export interface DiagramNodeModel {
  id: string;
  position: { x: number; y: number };
  parentNode?: string;
  parentId?: string;
  data: Record<string, any>;
  [key: string]: any;
}

export function absolutePosition(nodes: DiagramNodeModel[], id: string, visiting = new Set<string>()): { x: number; y: number } {
  const node = nodes.find((n) => n.id === id);
  if (!node || visiting.has(id)) return { x: 0, y: 0 };
  visiting.add(id);
  const parent = node.parentNode;
  const origin = parent ? absolutePosition(nodes, parent, visiting) : { x: 0, y: 0 };
  return { x: origin.x + node.position.x, y: origin.y + node.position.y };
}

export function descendants(nodes: DiagramNodeModel[], roots: Set<string>): Set<string> {
  const all = new Set(roots);
  let changed = true;
  while (changed) {
    changed = false;
    for (const n of nodes) {
      if (n.parentNode && all.has(n.parentNode) && !all.has(n.id)) {
        all.add(n.id);
        changed = true;
      }
    }
  }
  return all;
}

export function parentFirst(nodes: DiagramNodeModel[]): DiagramNodeModel[] {
  const done = new Set<string>();
  const result: DiagramNodeModel[] = [];
  const visit = (node: DiagramNodeModel, path = new Set<string>()) => {
    if (done.has(node.id) || path.has(node.id)) return;
    path.add(node.id);
    const parent = nodes.find((n) => n.id === node.parentNode);
    if (parent) visit(parent, path);
    done.add(node.id);
    result.push(node);
  };
  nodes.forEach((n) => visit(n));
  return result;
}

export function flattenNodes(nodes: DiagramNodeModel[]): DiagramNodeModel[] {
  return parentFirst(nodes).map((node) => {
    const { parentNode, extent, ...rest } = node;
    return { ...rest, position: absolutePosition(nodes, node.id), ...(parentNode ? { parentId: parentNode } : {}) };
  });
}

export function restoreNodes(nodes: DiagramNodeModel[], absolute = true): DiagramNodeModel[] {
  const restored = nodes.map((node) => {
    const parentId = node.parentId || node.parentNode;
    const parent = nodes.find((n) => n.id === parentId);
    const { parentId: _parentId, extent: _extent, ...rest } = node;
    return {
      ...rest,
      position: absolute && parent
        ? { x: node.position.x - parent.position.x, y: node.position.y - parent.position.y }
        : { ...node.position },
      ...(parent ? { parentNode: parent.id, expandParent: true } : {}),
    };
  });
  return parentFirst(restored);
}
