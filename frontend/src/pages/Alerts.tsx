import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { getAlerts, assignAlert, addAlertNote, closeAlert, createCase, getAnalysts } from '@/lib/api';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Textarea } from '@/components/ui/textarea';
import { AlertTriangle, Clock, User, Filter, Eye, UserPlus, MessageSquare, CheckCircle, XCircle, Briefcase } from 'lucide-react';
import { toast } from '@/hooks/use-toast';
import { useAuth } from '@/contexts/AuthContext';

interface Alert {
  alert_id: string;
  rule_name: string;
  customer_id: string;
  score: number;
  decision: string;
  reasons: string[];
  status: string;
  priority: string;
  assigned_to?: string;
  created_at: string;
}

export default function Alerts() {
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [priorityFilter, setPriorityFilter] = useState<string>('all');
  const [decisionFilter, setDecisionFilter] = useState<string>('all');
  const [selectedAlert, setSelectedAlert] = useState<Alert | null>(null);
  const [assignDialogOpen, setAssignDialogOpen] = useState(false);
  const [noteDialogOpen, setNoteDialogOpen] = useState(false);
  const [createCaseDialogOpen, setCreateCaseDialogOpen] = useState(false);
  const [assignTo, setAssignTo] = useState('');
  const [noteText, setNoteText] = useState('');
  const [caseData, setCaseData] = useState({
    case_type: 'transaction_fraud',
    priority: 'medium'
  });
  
  const queryClient = useQueryClient();
  const { user } = useAuth();
  const currentUser = user?.username || 'current-user';

  // Fetch analysts for assignment
  const { data: analysts = [] } = useQuery({
    queryKey: ['analysts'],
    queryFn: getAnalysts,
  });

  const { data: alerts = [], isLoading } = useQuery({
    queryKey: ['alerts', statusFilter !== 'all' ? { status: statusFilter } : {}],
    queryFn: () => getAlerts(statusFilter !== 'all' ? { status: statusFilter } : {}),
  });

  const assignMutation = useMutation({
    mutationFn: ({ alertId, assignedTo }: { alertId: string; assignedTo: string }) =>
      assignAlert(alertId, assignedTo),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['alerts'] });
      setAssignDialogOpen(false);
      setAssignTo('');
      toast({
        title: 'Success',
        description: 'Alert assigned successfully',
      });
    },
    onError: (error: any) => {
      toast({
        title: 'Error',
        description: error.message || 'Failed to assign alert',
        variant: 'destructive',
      });
    },
  });

  const noteMutation = useMutation({
    mutationFn: ({ alertId, noteText, createdBy }: { alertId: string; noteText: string; createdBy: string }) =>
      addAlertNote(alertId, noteText, createdBy),
    onSuccess: () => {
      setNoteDialogOpen(false);
      setNoteText('');
      toast({
        title: 'Success',
        description: 'Note added successfully',
      });
    },
    onError: (error: any) => {
      toast({
        title: 'Error',
        description: error.message || 'Failed to add note',
        variant: 'destructive',
      });
    },
  });

  const closeMutation = useMutation({
    mutationFn: (alertId: string) => closeAlert(alertId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['alerts'] });
      setSelectedAlert(null);
      toast({
        title: 'Success',
        description: 'Alert closed successfully',
      });
    },
    onError: (error: any) => {
      toast({
        title: 'Error',
        description: error.message || 'Failed to close alert',
        variant: 'destructive',
      });
    },
  });

  const createCaseMutation = useMutation({
    mutationFn: (data: any) => createCase(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['cases'] });
      setCreateCaseDialogOpen(false);
      setCaseData({ case_type: 'transaction_fraud', priority: 'medium' });
      toast({
        title: 'Success',
        description: 'Case created successfully from alert',
      });
    },
    onError: (error: any) => {
      toast({
        title: 'Error',
        description: error.message || 'Failed to create case',
        variant: 'destructive',
      });
    },
  });

  const getStatusVariant = (status: string) => {
    switch (status) {
      case 'open':
        return 'destructive';
      case 'assigned':
        return 'default';
      case 'reviewing':
        return 'secondary';
      case 'closed':
        return 'outline';
      default:
        return 'secondary';
    }
  };

  const getDecisionVariant = (decision: string) => {
    switch (decision) {
      case 'block':
        return 'destructive';
      case 'hold':
        return 'default';
      case 'step_up':
        return 'secondary';
      case 'allow':
        return 'outline';
      default:
        return 'secondary';
    }
  };

  const getPriorityVariant = (priority: string) => {
    switch (priority) {
      case 'critical':
        return 'destructive';
      case 'high':
        return 'destructive';
      case 'medium':
        return 'default';
      case 'low':
        return 'outline';
      default:
        return 'secondary';
    }
  };

  const filteredAlerts = alerts
    .filter((alert: Alert) => priorityFilter === 'all' || alert.priority === priorityFilter)
    .filter((alert: Alert) => decisionFilter === 'all' || alert.decision === decisionFilter);

  const stats = {
    total: alerts.length,
    open: alerts.filter((a: Alert) => a.status === 'open').length,
    assigned: alerts.filter((a: Alert) => a.status === 'assigned').length,
    critical: alerts.filter((a: Alert) => a.priority === 'critical').length,
  };

  if (isLoading) {
    return <div className="flex items-center justify-center h-96">Loading alerts...</div>;
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-4xl font-bold mb-2">Fraud Alerts</h1>
        <p className="text-muted-foreground">Monitor and manage fraud detection alerts</p>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <Card className="shadow-card">
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">Total Alerts</p>
                <p className="text-3xl font-bold">{stats.total}</p>
              </div>
              <AlertTriangle className="h-8 w-8 text-muted-foreground" />
            </div>
          </CardContent>
        </Card>

        <Card className="shadow-card">
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">Open</p>
                <p className="text-3xl font-bold text-destructive">{stats.open}</p>
              </div>
              <XCircle className="h-8 w-8 text-destructive" />
            </div>
          </CardContent>
        </Card>

        <Card className="shadow-card">
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">Assigned</p>
                <p className="text-3xl font-bold text-blue-600">{stats.assigned}</p>
              </div>
              <UserPlus className="h-8 w-8 text-blue-600" />
            </div>
          </CardContent>
        </Card>

        <Card className="shadow-card">
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">Critical</p>
                <p className="text-3xl font-bold text-destructive">{stats.critical}</p>
              </div>
              <AlertTriangle className="h-8 w-8 text-destructive" />
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Filters */}
      <Card className="shadow-card">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Filter className="h-5 w-5" />
            Filters
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="space-y-2">
              <Label>Status</Label>
              <Select value={statusFilter} onValueChange={setStatusFilter}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Statuses</SelectItem>
                  <SelectItem value="open">Open</SelectItem>
                  <SelectItem value="assigned">Assigned</SelectItem>
                  <SelectItem value="reviewing">Reviewing</SelectItem>
                  <SelectItem value="closed">Closed</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <Label>Priority</Label>
              <Select value={priorityFilter} onValueChange={setPriorityFilter}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Priorities</SelectItem>
                  <SelectItem value="critical">Critical</SelectItem>
                  <SelectItem value="high">High</SelectItem>
                  <SelectItem value="medium">Medium</SelectItem>
                  <SelectItem value="low">Low</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <Label>Decision</Label>
              <Select value={decisionFilter} onValueChange={setDecisionFilter}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Decisions</SelectItem>
                  <SelectItem value="block">Block</SelectItem>
                  <SelectItem value="hold">Hold</SelectItem>
                  <SelectItem value="step_up">Step Up</SelectItem>
                  <SelectItem value="allow">Allow</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Alerts List */}
      <div className="grid gap-6">
        {filteredAlerts.map((alert: Alert) => (
          <Card key={alert.alert_id} className="shadow-card hover:shadow-glow transition-all duration-300">
            <CardHeader>
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-3 flex-1">
                  <div className={`h-12 w-12 rounded-lg ${
                    alert.priority === 'critical' ? 'bg-gradient-danger' :
                    alert.priority === 'high' ? 'bg-gradient-warning' :
                    'bg-gradient-primary'
                  } flex items-center justify-center`}>
                    <AlertTriangle className="h-6 w-6 text-white" />
                  </div>
                  <div className="flex-1">
                    <CardTitle className="text-lg">{alert.rule_name}</CardTitle>
                    <p className="text-sm text-muted-foreground mt-1">
                      Customer: <span className="font-mono">{alert.customer_id}</span> • Score: {alert.score}
                    </p>
                  </div>
                </div>
                <div className="flex gap-2">
                  <Badge variant={getStatusVariant(alert.status)}>{alert.status}</Badge>
                  <Badge variant={getDecisionVariant(alert.decision)}>{alert.decision}</Badge>
                  <Badge variant={getPriorityVariant(alert.priority)} className="capitalize">
                    {alert.priority}
                  </Badge>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {alert.reasons && alert.reasons.length > 0 && (
                  <div>
                    <h4 className="font-semibold text-sm mb-2">Fraud Indicators</h4>
                    <div className="flex flex-wrap gap-2">
                      {alert.reasons.map((reason: string, idx: number) => (
                        <Badge key={idx} variant="secondary" className="text-xs">
                          {reason.replace(/_/g, ' ')}
                        </Badge>
                      ))}
                    </div>
                  </div>
                )}

                <div className="flex gap-4 text-sm text-muted-foreground border-t pt-4">
                  <div className="flex items-center gap-2">
                    <Clock className="h-4 w-4" />
                    {new Date(alert.created_at).toLocaleString()}
                  </div>
                  {alert.assigned_to && (
                    <div className="flex items-center gap-2">
                      <User className="h-4 w-4" />
                      {alert.assigned_to}
                    </div>
                  )}
                </div>

                <div className="flex gap-2 border-t pt-4">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setSelectedAlert(alert)}
                  >
                    <Eye className="h-4 w-4 mr-2" />
                    View Details
                  </Button>
                  
                  {alert.status !== 'closed' && (
                    <>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => {
                          setSelectedAlert(alert);
                          setCreateCaseDialogOpen(true);
                        }}
                      >
                        <Briefcase className="h-4 w-4 mr-2" />
                        Create Case
                      </Button>

                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => {
                          setSelectedAlert(alert);
                          setAssignDialogOpen(true);
                        }}
                      >
                        <UserPlus className="h-4 w-4 mr-2" />
                        Assign
                      </Button>

                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => {
                          setSelectedAlert(alert);
                          setNoteDialogOpen(true);
                        }}
                      >
                        <MessageSquare className="h-4 w-4 mr-2" />
                        Add Note
                      </Button>

                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => closeMutation.mutate(alert.alert_id)}
                      >
                        <CheckCircle className="h-4 w-4 mr-2" />
                        Close
                      </Button>
                    </>
                  )}
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {filteredAlerts.length === 0 && (
        <Card className="shadow-card">
          <CardContent className="flex flex-col items-center justify-center py-16">
            <AlertTriangle className="h-16 w-16 text-muted-foreground mb-4" />
            <h3 className="text-xl font-semibold mb-2">No alerts found</h3>
            <p className="text-muted-foreground">
              {statusFilter !== 'all' || priorityFilter !== 'all' || decisionFilter !== 'all'
                ? 'Try adjusting your filters'
                : 'All clear! No fraud alerts at the moment'}
            </p>
          </CardContent>
        </Card>
      )}

      {/* Assign Dialog */}
      <Dialog open={assignDialogOpen} onOpenChange={setAssignDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Assign Alert</DialogTitle>
            <DialogDescription>
              Assign this alert to an analyst for review
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label htmlFor="assignTo">Assign To</Label>
              <Select value={assignTo} onValueChange={setAssignTo}>
                <SelectTrigger>
                  <SelectValue placeholder="Select an analyst" />
                </SelectTrigger>
                <SelectContent>
                  {analysts.map((analyst) => (
                    <SelectItem key={analyst.user_id} value={analyst.user_id}>
                      {analyst.full_name} ({analyst.email})
                      {analyst.team && ` - ${analyst.team}`}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setAssignDialogOpen(false)}>
              Cancel
            </Button>
            <Button
              onClick={() => {
                if (selectedAlert && assignTo) {
                  assignMutation.mutate({ alertId: selectedAlert.alert_id, assignedTo: assignTo });
                }
              }}
              disabled={!assignTo}
            >
              Assign
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Note Dialog */}
      <Dialog open={noteDialogOpen} onOpenChange={setNoteDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Add Note</DialogTitle>
            <DialogDescription>
              Add a note or comment about this alert
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label htmlFor="note">Note</Label>
              <Textarea
                id="note"
                placeholder="Enter your note here..."
                value={noteText}
                onChange={(e) => setNoteText(e.target.value)}
                rows={4}
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setNoteDialogOpen(false)}>
              Cancel
            </Button>
            <Button
              onClick={() => {
                if (selectedAlert && noteText) {
                  noteMutation.mutate({
                    alertId: selectedAlert.alert_id,
                    noteText,
                    createdBy: 'current-user',
                  });
                }
              }}
              disabled={!noteText}
            >
              Add Note
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Create Case Dialog */}
      <Dialog open={createCaseDialogOpen} onOpenChange={setCreateCaseDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Create Case from Alert</DialogTitle>
            <DialogDescription>
              Create a new investigation case for this alert
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label>Alert Information</Label>
              {selectedAlert && (
                <div className="p-3 rounded-lg bg-muted">
                  <p className="text-sm"><span className="font-medium">Alert ID:</span> {selectedAlert.alert_id}</p>
                  <p className="text-sm"><span className="font-medium">Customer ID:</span> {selectedAlert.customer_id}</p>
                  <p className="text-sm"><span className="font-medium">Rule:</span> {selectedAlert.rule_name}</p>
                  <p className="text-sm"><span className="font-medium">Score:</span> {selectedAlert.score}</p>
                </div>
              )}
            </div>
            <div className="space-y-2">
              <Label htmlFor="case_type">Case Type</Label>
              <Select value={caseData.case_type} onValueChange={(value) => setCaseData({ ...caseData, case_type: value })}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="transaction_fraud">Transaction Fraud</SelectItem>
                  <SelectItem value="account_takeover">Account Takeover</SelectItem>
                  <SelectItem value="identity_theft">Identity Theft</SelectItem>
                  <SelectItem value="payment_fraud">Payment Fraud</SelectItem>
                  <SelectItem value="synthetic_identity">Synthetic Identity</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label htmlFor="priority">Priority</Label>
              <Select value={caseData.priority} onValueChange={(value) => setCaseData({ ...caseData, priority: value })}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="low">Low</SelectItem>
                  <SelectItem value="medium">Medium</SelectItem>
                  <SelectItem value="high">High</SelectItem>
                  <SelectItem value="critical">Critical</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setCreateCaseDialogOpen(false)}>
              Cancel
            </Button>
            <Button
              onClick={() => {
                if (selectedAlert) {
                  createCaseMutation.mutate({
                    alert_id: selectedAlert.alert_id,
                    customer_id: selectedAlert.customer_id,
                    case_type: caseData.case_type,
                    priority: caseData.priority,
                    created_by: currentUser
                  });
                }
              }}
            >
              Create Case
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Alert Details Dialog */}
      {selectedAlert && !assignDialogOpen && !noteDialogOpen && !createCaseDialogOpen && (
        <Dialog open={!!selectedAlert} onOpenChange={() => setSelectedAlert(null)}>
          <DialogContent className="max-w-2xl">
            <DialogHeader>
              <DialogTitle>Alert Details</DialogTitle>
              <DialogDescription>
                Alert ID: {selectedAlert.alert_id}
              </DialogDescription>
            </DialogHeader>
            <div className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label>Rule Name</Label>
                  <p className="text-sm mt-1">{selectedAlert.rule_name}</p>
                </div>
                <div>
                  <Label>Customer ID</Label>
                  <p className="text-sm mt-1 font-mono">{selectedAlert.customer_id}</p>
                </div>
                <div>
                  <Label>Score</Label>
                  <p className="text-sm mt-1">{selectedAlert.score}</p>
                </div>
                <div>
                  <Label>Decision</Label>
                  <p className="text-sm mt-1">
                    <Badge variant={getDecisionVariant(selectedAlert.decision)}>
                      {selectedAlert.decision}
                    </Badge>
                  </p>
                </div>
                <div>
                  <Label>Status</Label>
                  <p className="text-sm mt-1">
                    <Badge variant={getStatusVariant(selectedAlert.status)}>
                      {selectedAlert.status}
                    </Badge>
                  </p>
                </div>
                <div>
                  <Label>Priority</Label>
                  <p className="text-sm mt-1">
                    <Badge variant={getPriorityVariant(selectedAlert.priority)} className="capitalize">
                      {selectedAlert.priority}
                    </Badge>
                  </p>
                </div>
              </div>

              {selectedAlert.reasons && selectedAlert.reasons.length > 0 && (
                <div>
                  <Label>Fraud Indicators</Label>
                  <div className="flex flex-wrap gap-2 mt-2">
                    {selectedAlert.reasons.map((reason: string, idx: number) => (
                      <Badge key={idx} variant="secondary">
                        {reason.replace(/_/g, ' ')}
                      </Badge>
                    ))}
                  </div>
                </div>
              )}

              <div>
                <Label>Created</Label>
                <p className="text-sm mt-1">{new Date(selectedAlert.created_at).toLocaleString()}</p>
              </div>

              {selectedAlert.assigned_to && (
                <div>
                  <Label>Assigned To</Label>
                  <p className="text-sm mt-1">{selectedAlert.assigned_to}</p>
                </div>
              )}
            </div>
            <DialogFooter>
              <Button variant="outline" onClick={() => setSelectedAlert(null)}>
                Close
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      )}
    </div>
  );
}
