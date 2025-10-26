import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from '@/components/ui/dialog';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import {
  Plus,
  Edit,
  Trash2,
  Eye,
  Code,
  Shield,
  Calendar,
  User,
  AlertCircle,
} from 'lucide-react';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { toast } from 'sonner';

// Mock data that matches the rules structure
const mockCustomRules = [
  {
    rule_id: 'CR-001',
    name: 'High Amount Transaction Check',
    owner: 'fraud-team',
    status: 'published',
    version: 1,
    created_at: '2024-01-15T10:30:00Z',
    last_updated: '2024-02-01T14:20:00Z',
    description: 'Detects transactions exceeding $10,000 USD',
    pattern_type: 'amount_threshold',
    severity: 85,
    alert_count: 156,
    matches: 3420,
    precision: 92.3,
  },
  {
    rule_id: 'CR-002',
    name: 'Velocity Check',
    owner: 'fraud-team',
    status: 'active',
    version: 2,
    created_at: '2024-01-10T09:15:00Z',
    last_updated: '2024-02-10T16:45:00Z',
    description: 'Monitors transaction frequency per hour',
    pattern_type: 'velocity',
    severity: 75,
    alert_count: 89,
    matches: 1245,
    precision: 87.5,
  },
  {
    rule_id: 'CR-003',
    name: 'Age Verification',
    owner: 'compliance-team',
    status: 'draft',
    version: 1,
    created_at: '2024-02-05T11:00:00Z',
    last_updated: '2024-02-05T11:00:00Z',
    description: 'Verifies customer age is within acceptable range',
    pattern_type: 'age_check',
    severity: 100,
    alert_count: 0,
    matches: 0,
    precision: 0,
  },
  {
    rule_id: 'CR-004',
    name: 'Duplicate Identity Check',
    owner: 'fraud-team',
    status: 'published',
    version: 3,
    created_at: '2023-12-20T08:00:00Z',
    last_updated: '2024-01-25T12:30:00Z',
    description: 'Detects duplicate national ID or phone numbers',
    pattern_type: 'duplicate_detection',
    severity: 90,
    alert_count: 234,
    matches: 567,
    precision: 94.2,
  },
  {
    rule_id: 'CR-005',
    name: 'Device Fingerprint Check',
    owner: 'security-team',
    status: 'active',
    version: 2,
    created_at: '2024-01-08T14:20:00Z',
    last_updated: '2024-02-08T09:15:00Z',
    description: 'Verifies device reputation and fingerprint',
    pattern_type: 'device_check',
    severity: 70,
    alert_count: 67,
    matches: 890,
    precision: 88.9,
  },
  {
    rule_id: 'CR-006',
    name: 'Location Anomaly Detection',
    owner: 'fraud-team',
    status: 'published',
    version: 1,
    created_at: '2024-01-25T13:45:00Z',
    last_updated: '2024-02-12T10:00:00Z',
    description: 'Detects transactions from unusual geographic locations',
    pattern_type: 'location_anomaly',
    severity: 65,
    alert_count: 45,
    matches: 123,
    precision: 85.3,
  },
  {
    rule_id: 'CR-007',
    name: 'Credit Score Check',
    owner: 'risk-team',
    status: 'archived',
    version: 3,
    created_at: '2023-11-15T10:00:00Z',
    last_updated: '2024-01-10T15:30:00Z',
    description: 'Validates customer credit score threshold',
    pattern_type: 'credit_score',
    severity: 80,
    alert_count: 12,
    matches: 678,
    precision: 90.1,
  },
  {
    rule_id: 'CR-008',
    name: 'Account Age Validation',
    owner: 'fraud-team',
    status: 'active',
    version: 1,
    created_at: '2024-02-01T09:30:00Z',
    last_updated: '2024-02-15T11:20:00Z',
    description: 'Checks account creation date for new high-value transactions',
    pattern_type: 'account_age',
    severity: 60,
    alert_count: 23,
    matches: 456,
    precision: 83.2,
  },
];

export default function CustomRules() {
  const [rules, setRules] = useState(mockCustomRules);
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [isDetailsDialogOpen, setIsDetailsDialogOpen] = useState(false);
  const [selectedRule, setSelectedRule] = useState<any>(null);
  const [editingRule, setEditingRule] = useState<any>(null);

  const handleDelete = (ruleId: string, ruleName: string) => {
    if (confirm(`Are you sure you want to delete "${ruleName}"?`)) {
      setRules(rules.filter((r) => r.rule_id !== ruleId));
      toast.success('Rule deleted successfully');
    }
  };

  const handleEdit = (rule: any) => {
    setEditingRule({ ...rule });
    setIsDialogOpen(true);
  };

  const handleViewDetails = (rule: any) => {
    setSelectedRule(rule);
    setIsDetailsDialogOpen(true);
  };

  const handleSave = () => {
    if (editingRule) {
      const index = rules.findIndex((r) => r.rule_id === editingRule.rule_id);
      if (index !== -1) {
        const updatedRules = [...rules];
        updatedRules[index] = {
          ...updatedRules[index],
          ...editingRule,
          last_updated: new Date().toISOString(),
          version: updatedRules[index].version + 1,
        };
        setRules(updatedRules);
        toast.success('Rule updated successfully');
      } else {
        // New rule
        const newRule = {
          ...editingRule,
          rule_id: `CR-${String(rules.length + 1).padStart(3, '0')}`,
          version: 1,
          created_at: new Date().toISOString(),
          last_updated: new Date().toISOString(),
          alert_count: 0,
          matches: 0,
          precision: 0,
        };
        setRules([...rules, newRule]);
        toast.success('Rule created successfully');
      }
    }
    setIsDialogOpen(false);
    setEditingRule(null);
  };

  const handleCreate = () => {
    setEditingRule({
      name: '',
      owner: 'fraud-team',
      status: 'draft',
      description: '',
      pattern_type: 'amount_threshold',
      severity: 75,
    });
    setIsDialogOpen(true);
  };

  const getStatusBadge = (status: string) => {
    const variants: Record<string, 'default' | 'secondary' | 'destructive' | 'outline'> = {
      published: 'default',
      active: 'default',
      draft: 'secondary',
      archived: 'outline',
    };

    return (
      <Badge variant={variants[status] || 'outline'} className="text-xs px-2 py-0.5">
        {status.toUpperCase()}
      </Badge>
    );
  };

  const getSeverityBadge = (severity: number) => {
    let variant: 'default' | 'secondary' | 'destructive' | 'outline';
    if (severity >= 90) variant = 'destructive';
    else if (severity >= 75) variant = 'default';
    else variant = 'secondary';

    return (
      <Badge variant={variant} className="text-xs px-2 py-0.5">
        {severity}
      </Badge>
    );
  };

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-4xl font-bold mb-2 flex items-center gap-3">
            <Code className="h-10 w-10 text-primary" />
            Custom Rules
          </h1>
          <p className="text-muted-foreground">
            Manage custom fraud detection rules and configurations
          </p>
        </div>

        <Button onClick={handleCreate} className="bg-gradient-primary gap-2">
          <Plus className="h-4 w-4" />
          Create Rule
        </Button>
      </div>

      {/* Stats Cards */}
      <div className="grid gap-6 md:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Total Rules</CardTitle>
            <Code className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{rules.length}</div>
            <p className="text-xs text-muted-foreground mt-1">
              {rules.filter((r) => r.status === 'published' || r.status === 'active').length}{' '}
              active
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Total Alerts</CardTitle>
            <AlertCircle className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {rules.reduce((sum, r) => sum + r.alert_count, 0)}
            </div>
            <p className="text-xs text-muted-foreground mt-1">Last 30 days</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Total Matches</CardTitle>
            <Shield className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {rules.reduce((sum, r) => sum + r.matches, 0).toLocaleString()}
            </div>
            <p className="text-xs text-muted-foreground mt-1">All time</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Avg Precision</CardTitle>
            <Code className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {rules.filter((r) => r.precision > 0).length > 0
                ? (
                    rules
                      .filter((r) => r.precision > 0)
                      .reduce((sum, r) => sum + r.precision, 0) /
                    rules.filter((r) => r.precision > 0).length
                  ).toFixed(1)
                : 0}
              %
            </div>
            <p className="text-xs text-muted-foreground mt-1">
              {rules.filter((r) => r.precision > 0).length} rules reporting
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Data Table */}
      <Card>
        <CardHeader>
          <CardTitle>Custom Rules List</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="rounded-md border">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Rule ID</TableHead>
                  <TableHead>Name</TableHead>
                  <TableHead>Owner</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Pattern Type</TableHead>
                  <TableHead>Severity</TableHead>
                  <TableHead>Alerts</TableHead>
                  <TableHead>Precision</TableHead>
                  <TableHead className="text-right">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {rules.map((rule) => (
                  <TableRow key={rule.rule_id}>
                    <TableCell className="font-mono text-sm font-medium">
                      {rule.rule_id}
                    </TableCell>
                    <TableCell className="font-medium">{rule.name}</TableCell>
                    <TableCell>
                      <div className="flex items-center gap-2">
                        <User className="h-3 w-3 text-muted-foreground" />
                        <span className="text-sm">{rule.owner}</span>
                      </div>
                    </TableCell>
                    <TableCell>{getStatusBadge(rule.status)}</TableCell>
                    <TableCell>
                      <code className="text-xs bg-muted px-2 py-1 rounded">
                        {rule.pattern_type}
                      </code>
                    </TableCell>
                    <TableCell>{getSeverityBadge(rule.severity)}</TableCell>
                    <TableCell>
                      <div className="flex items-center gap-2">
                        <AlertCircle className="h-3 w-3 text-muted-foreground" />
                        <span className="text-sm font-medium">{rule.alert_count}</span>
                      </div>
                    </TableCell>
                    <TableCell>
                      <span className="text-sm font-medium">
                        {rule.precision > 0 ? `${rule.precision}%` : '-'}
                      </span>
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="flex items-center justify-end gap-2">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleViewDetails(rule)}
                        >
                          <Eye className="h-4 w-4" />
                        </Button>
                        <Button variant="ghost" size="sm" onClick={() => handleEdit(rule)}>
                          <Edit className="h-4 w-4" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleDelete(rule.rule_id, rule.name)}
                        >
                          <Trash2 className="h-4 w-4 text-destructive" />
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        </CardContent>
      </Card>

      {/* Create/Edit Dialog */}
      <Dialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
        <DialogContent className="max-w-2xl">
          <DialogHeader>
            <DialogTitle>{editingRule?.rule_id ? 'Edit Rule' : 'Create Rule'}</DialogTitle>
            <DialogDescription>
              {editingRule?.rule_id
                ? 'Update the custom rule configuration'
                : 'Create a new custom fraud detection rule'}
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label htmlFor="rule-name">Rule Name *</Label>
              <Input
                id="rule-name"
                value={editingRule?.name || ''}
                onChange={(e) => setEditingRule({ ...editingRule, name: e.target.value })}
                placeholder="e.g., High Amount Check"
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="rule-owner">Owner *</Label>
              <Input
                id="rule-owner"
                value={editingRule?.owner || ''}
                onChange={(e) => setEditingRule({ ...editingRule, owner: e.target.value })}
                placeholder="e.g., fraud-team"
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="rule-description">Description</Label>
              <Textarea
                id="rule-description"
                value={editingRule?.description || ''}
                onChange={(e) =>
                  setEditingRule({ ...editingRule, description: e.target.value })
                }
                placeholder="Describe what this rule detects..."
                rows={3}
              />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="rule-pattern">Pattern Type *</Label>
                <Input
                  id="rule-pattern"
                  value={editingRule?.pattern_type || ''}
                  onChange={(e) =>
                    setEditingRule({ ...editingRule, pattern_type: e.target.value })
                  }
                  placeholder="e.g., amount_threshold"
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="rule-severity">Severity (0-100)</Label>
                <Input
                  id="rule-severity"
                  type="number"
                  min="0"
                  max="100"
                  value={editingRule?.severity || ''}
                  onChange={(e) =>
                    setEditingRule({ ...editingRule, severity: parseInt(e.target.value) || 0 })
                  }
                />
              </div>
            </div>
          </div>

          <DialogFooter>
            <Button variant="outline" onClick={() => setIsDialogOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleSave} className="bg-gradient-primary">
              {editingRule?.rule_id ? 'Update' : 'Create'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Details Dialog */}
      <Dialog open={isDetailsDialogOpen} onOpenChange={setIsDetailsDialogOpen}>
        <DialogContent className="max-w-3xl">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Code className="h-5 w-5" />
              Rule Details
            </DialogTitle>
            <DialogDescription>Complete information about the rule</DialogDescription>
          </DialogHeader>

          {selectedRule && (
            <div className="space-y-6 py-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label className="text-xs text-muted-foreground">Rule ID</Label>
                  <p className="text-sm font-mono font-medium">{selectedRule.rule_id}</p>
                </div>
                <div>
                  <Label className="text-xs text-muted-foreground">Version</Label>
                  <p className="text-sm font-medium">v{selectedRule.version}</p>
                </div>
                <div>
                  <Label className="text-xs text-muted-foreground">Owner</Label>
                  <p className="text-sm font-medium">{selectedRule.owner}</p>
                </div>
                <div>
                  <Label className="text-xs text-muted-foreground">Status</Label>
                  <div className="mt-1">{getStatusBadge(selectedRule.status)}</div>
                </div>
                <div>
                  <Label className="text-xs text-muted-foreground">Created</Label>
                  <p className="text-sm font-medium">
                    {new Date(selectedRule.created_at).toLocaleDateString()}
                  </p>
                </div>
                <div>
                  <Label className="text-xs text-muted-foreground">Last Updated</Label>
                  <p className="text-sm font-medium">
                    {new Date(selectedRule.last_updated).toLocaleDateString()}
                  </p>
                </div>
              </div>

              <div className="space-y-2">
                <Label className="text-xs text-muted-foreground">Description</Label>
                <p className="text-sm">{selectedRule.description}</p>
              </div>

              <div className="space-y-2">
                <Label className="text-xs text-muted-foreground">Pattern Type</Label>
                <code className="text-sm bg-muted px-3 py-2 rounded block">
                  {selectedRule.pattern_type}
                </code>
              </div>

              <div className="grid grid-cols-3 gap-4 pt-4 border-t">
                <div>
                  <Label className="text-xs text-muted-foreground">Severity</Label>
                  <div className="mt-1">{getSeverityBadge(selectedRule.severity)}</div>
                </div>
                <div>
                  <Label className="text-xs text-muted-foreground">Alert Count</Label>
                  <p className="text-sm font-bold text-primary">{selectedRule.alert_count}</p>
                </div>
                <div>
                  <Label className="text-xs text-muted-foreground">Precision</Label>
                  <p className="text-sm font-bold text-success">
                    {selectedRule.precision > 0 ? `${selectedRule.precision}%` : 'N/A'}
                  </p>
                </div>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}
