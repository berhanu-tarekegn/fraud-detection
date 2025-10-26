import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { getCases, getCase, createCase, updateCase, assignCase, addCaseNote, resolveCase, closeCase, getAnalysts } from '@/lib/api';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Textarea } from '@/components/ui/textarea';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Briefcase, Clock, User, Filter, Eye, UserPlus, MessageSquare, CheckCircle, XCircle, Plus, DollarSign, FileText } from 'lucide-react';
import { toast } from '@/hooks/use-toast';
import { useAuth } from '@/contexts/AuthContext';

interface Analyst {
  user_id: string;
  full_name: string;
  email: string;
  team?: string;
}

interface Case {
  case_id: string;
  alert_id: string;
  case_number: string;
  case_type: string;
  customer_id: string;
  status: string;
  priority: string;
  assigned_to?: string;
  fraud_amount?: number;
  disposition?: string;
  created_at: string;
  updated_at: string;
  resolved_at?: string;
  created_by: string;
}

interface CaseDetail extends Case {
  notes: Array<{
    note_id: string;
    case_id: string;
    note_text: string;
    created_by: string;
    created_at: string;
  }>;
  activities: Array<{
    activity_id: string;
    activity_type: string;
    activity_description: string;
    performed_by: string;
    performed_at: string;
  }>;
}

export default function Cases() {
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [priorityFilter, setPriorityFilter] = useState<string>('all');
  const [selectedCase, setSelectedCase] = useState<string | null>(null);
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [assignDialogOpen, setAssignDialogOpen] = useState(false);
  const [updateDialogOpen, setUpdateDialogOpen] = useState(false);
  const [noteDialogOpen, setNoteDialogOpen] = useState(false);
  const [resolveDialogOpen, setResolveDialogOpen] = useState(false);
  
  const [newCase, setNewCase] = useState({
    alert_id: '',
    case_type: 'transaction_fraud',
    customer_id: '',
    priority: 'medium'
  });
  const [assignTo, setAssignTo] = useState('');
  const [updateData, setUpdateData] = useState({
    status: '',
    priority: '',
    fraud_amount: ''
  });
  const [noteText, setNoteText] = useState('');
  const [resolveData, setResolveData] = useState({
    disposition: 'true_positive',
    fraud_amount: ''
  });
  
  const queryClient = useQueryClient();
  const { user } = useAuth();
  const currentUser = user?.username || 'current-user';

  const { data: cases = [], isLoading } = useQuery({
    queryKey: ['cases', statusFilter !== 'all' ? { status: statusFilter } : {}],
    queryFn: () => getCases(statusFilter !== 'all' ? { status: statusFilter } : {}),
  });

  const { data: analysts = [] } = useQuery<Analyst[]>({
    queryKey: ['analysts'],
    queryFn: getAnalysts,
  });

  const { data: caseDetail } = useQuery({
    queryKey: ['case', selectedCase],
    queryFn: () => getCase(selectedCase!),
    enabled: !!selectedCase,
  });

  const createMutation = useMutation({
    mutationFn: (data: any) => createCase(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['cases'] });
      setCreateDialogOpen(false);
      setNewCase({ alert_id: '', case_type: 'transaction_fraud', customer_id: '', priority: 'medium' });
      toast({
        title: 'Success',
        description: 'Case created successfully',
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

  const assignMutation = useMutation({
    mutationFn: ({ caseId, assignedTo }: { caseId: string; assignedTo: string }) =>
      assignCase(caseId, assignedTo, currentUser),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['cases'] });
      queryClient.invalidateQueries({ queryKey: ['case', selectedCase] });
      setAssignDialogOpen(false);
      setAssignTo('');
      toast({
        title: 'Success',
        description: 'Case assigned successfully',
      });
    },
    onError: (error: any) => {
      toast({
        title: 'Error',
        description: error.message || 'Failed to assign case',
        variant: 'destructive',
      });
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({ caseId, data }: { caseId: string; data: any }) =>
      updateCase(caseId, data, currentUser),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['cases'] });
      queryClient.invalidateQueries({ queryKey: ['case', selectedCase] });
      setUpdateDialogOpen(false);
      toast({
        title: 'Success',
        description: 'Case updated successfully',
      });
    },
    onError: (error: any) => {
      toast({
        title: 'Error',
        description: error.message || 'Failed to update case',
        variant: 'destructive',
      });
    },
  });

  const noteMutation = useMutation({
    mutationFn: ({ caseId, noteText }: { caseId: string; noteText: string }) =>
      addCaseNote(caseId, noteText, currentUser),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['case', selectedCase] });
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

  const resolveMutation = useMutation({
    mutationFn: ({ caseId, data }: { caseId: string; data: any }) =>
      resolveCase(caseId, { ...data, resolved_by: currentUser }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['cases'] });
      queryClient.invalidateQueries({ queryKey: ['case', selectedCase] });
      setResolveDialogOpen(false);
      toast({
        title: 'Success',
        description: 'Case resolved successfully',
      });
    },
    onError: (error: any) => {
      toast({
        title: 'Error',
        description: error.message || 'Failed to resolve case',
        variant: 'destructive',
      });
    },
  });

  const closeMutation = useMutation({
    mutationFn: (caseId: string) => closeCase(caseId, currentUser),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['cases'] });
      queryClient.invalidateQueries({ queryKey: ['case', selectedCase] });
      setSelectedCase(null);
      toast({
        title: 'Success',
        description: 'Case closed successfully',
      });
    },
    onError: (error: any) => {
      toast({
        title: 'Error',
        description: error.message || 'Failed to close case',
        variant: 'destructive',
      });
    },
  });

  const getStatusVariant = (status: string) => {
    switch (status) {
      case 'open':
        return 'destructive';
      case 'investigating':
        return 'default';
      case 'resolved':
        return 'secondary';
      case 'closed':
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

  const filteredCases = cases
    .filter((c: Case) => priorityFilter === 'all' || c.priority === priorityFilter);

  const stats = {
    total: cases.length,
    open: cases.filter((c: Case) => c.status === 'open').length,
    investigating: cases.filter((c: Case) => c.status === 'investigating').length,
    resolved: cases.filter((c: Case) => c.status === 'resolved').length,
  };

  if (isLoading) {
    return <div className="flex items-center justify-center h-96">Loading cases...</div>;
  }

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-4xl font-bold mb-2">Investigation Cases</h1>
          <p className="text-muted-foreground">Track and manage fraud investigation cases</p>
        </div>
        <Button onClick={() => setCreateDialogOpen(true)}>
          <Plus className="h-4 w-4 mr-2" />
          Create Case
        </Button>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <Card className="shadow-card">
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">Total Cases</p>
                <p className="text-3xl font-bold">{stats.total}</p>
              </div>
              <Briefcase className="h-8 w-8 text-muted-foreground" />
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
                <p className="text-sm text-muted-foreground">Investigating</p>
                <p className="text-3xl font-bold text-blue-600">{stats.investigating}</p>
              </div>
              <Eye className="h-8 w-8 text-blue-600" />
            </div>
          </CardContent>
        </Card>

        <Card className="shadow-card">
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">Resolved</p>
                <p className="text-3xl font-bold text-green-600">{stats.resolved}</p>
              </div>
              <CheckCircle className="h-8 w-8 text-green-600" />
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
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label>Status</Label>
              <Select value={statusFilter} onValueChange={setStatusFilter}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Statuses</SelectItem>
                  <SelectItem value="open">Open</SelectItem>
                  <SelectItem value="investigating">Investigating</SelectItem>
                  <SelectItem value="resolved">Resolved</SelectItem>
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
          </div>
        </CardContent>
      </Card>

      {/* Cases List */}
      <div className="grid gap-6">
        {filteredCases.map((caseItem: Case) => (
          <Card key={caseItem.case_id} className="shadow-card hover:shadow-glow transition-all duration-300">
            <CardHeader>
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-3 flex-1">
                  <div className={`h-12 w-12 rounded-lg ${
                    caseItem.priority === 'critical' ? 'bg-gradient-danger' :
                    caseItem.priority === 'high' ? 'bg-gradient-warning' :
                    'bg-gradient-primary'
                  } flex items-center justify-center`}>
                    <Briefcase className="h-6 w-6 text-white" />
                  </div>
                  <div className="flex-1">
                    <CardTitle className="text-lg">{caseItem.case_number}</CardTitle>
                    <p className="text-sm text-muted-foreground mt-1">
                      {caseItem.case_type?.replace(/_/g, ' ').toUpperCase()} • Customer:{' '}
                      <span className="font-mono">{caseItem.customer_id}</span>
                    </p>
                  </div>
                </div>
                <div className="flex gap-2">
                  <Badge variant={getStatusVariant(caseItem.status)}>{caseItem.status}</Badge>
                  <Badge variant={getPriorityVariant(caseItem.priority)} className="capitalize">
                    {caseItem.priority}
                  </Badge>
                  {caseItem.disposition && (
                    <Badge variant="secondary">{caseItem.disposition}</Badge>
                  )}
                </div>
              </div>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {caseItem.fraud_amount && (
                  <div className="flex items-center justify-between p-3 rounded-lg bg-destructive/10">
                    <span className="text-sm font-medium">Fraud Amount</span>
                    <span className="font-bold text-destructive">
                      ${parseFloat(caseItem.fraud_amount.toString()).toLocaleString()}
                    </span>
                  </div>
                )}

                <div className="flex gap-4 text-sm text-muted-foreground border-t pt-4">
                  <div className="flex items-center gap-2">
                    <Clock className="h-4 w-4" />
                    {new Date(caseItem.created_at).toLocaleString()}
                  </div>
                  {caseItem.assigned_to && (
                    <div className="flex items-center gap-2">
                      <User className="h-4 w-4" />
                      {caseItem.assigned_to}
                    </div>
                  )}
                </div>

                <div className="flex gap-2 border-t pt-4">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setSelectedCase(caseItem.case_id)}
                  >
                    <Eye className="h-4 w-4 mr-2" />
                    View Details
                  </Button>
                  
                  {caseItem.status !== 'closed' && (
                    <>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => {
                          setSelectedCase(caseItem.case_id);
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
                          setSelectedCase(caseItem.case_id);
                          setUpdateDialogOpen(true);
                          setUpdateData({
                            status: caseItem.status,
                            priority: caseItem.priority,
                            fraud_amount: caseItem.fraud_amount?.toString() || ''
                          });
                        }}
                      >
                        <FileText className="h-4 w-4 mr-2" />
                        Update
                      </Button>

                      {caseItem.status !== 'resolved' && (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => {
                            setSelectedCase(caseItem.case_id);
                            setResolveDialogOpen(true);
                          }}
                        >
                          <CheckCircle className="h-4 w-4 mr-2" />
                          Resolve
                        </Button>
                      )}
                    </>
                  )}
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {filteredCases.length === 0 && (
        <Card className="shadow-card">
          <CardContent className="flex flex-col items-center justify-center py-16">
            <Briefcase className="h-16 w-16 text-muted-foreground mb-4" />
            <h3 className="text-xl font-semibold mb-2">No cases found</h3>
            <p className="text-muted-foreground">
              {statusFilter !== 'all' || priorityFilter !== 'all'
                ? 'Try adjusting your filters'
                : 'No investigation cases at the moment'}
            </p>
          </CardContent>
        </Card>
      )}

      {/* Create Case Dialog */}
      <Dialog open={createDialogOpen} onOpenChange={setCreateDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Create New Case</DialogTitle>
            <DialogDescription>
              Create a new investigation case from an alert
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label htmlFor="alert_id">Alert ID</Label>
              <Input
                id="alert_id"
                placeholder="Enter alert UUID"
                value={newCase.alert_id}
                onChange={(e) => setNewCase({ ...newCase, alert_id: e.target.value })}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="customer_id">Customer ID</Label>
              <Input
                id="customer_id"
                placeholder="Enter customer ID"
                value={newCase.customer_id}
                onChange={(e) => setNewCase({ ...newCase, customer_id: e.target.value })}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="case_type">Case Type</Label>
              <Select value={newCase.case_type} onValueChange={(value) => setNewCase({ ...newCase, case_type: value })}>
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
              <Select value={newCase.priority} onValueChange={(value) => setNewCase({ ...newCase, priority: value })}>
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
            <Button variant="outline" onClick={() => setCreateDialogOpen(false)}>
              Cancel
            </Button>
            <Button
              onClick={() => {
                if (newCase.alert_id && newCase.customer_id) {
                  createMutation.mutate({ ...newCase, created_by: currentUser });
                }
              }}
              disabled={!newCase.alert_id || !newCase.customer_id}
            >
              Create Case
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Assign Dialog */}
      <Dialog open={assignDialogOpen} onOpenChange={setAssignDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Assign Case</DialogTitle>
            <DialogDescription>
              Assign this case to an analyst for investigation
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
                if (selectedCase && assignTo) {
                  assignMutation.mutate({ caseId: selectedCase, assignedTo: assignTo });
                }
              }}
              disabled={!assignTo}
            >
              Assign
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Update Dialog */}
      <Dialog open={updateDialogOpen} onOpenChange={setUpdateDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Update Case</DialogTitle>
            <DialogDescription>
              Update case status, priority, or fraud amount
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label htmlFor="status">Status</Label>
              <Select value={updateData.status} onValueChange={(value) => setUpdateData({ ...updateData, status: value })}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="open">Open</SelectItem>
                  <SelectItem value="investigating">Investigating</SelectItem>
                  <SelectItem value="resolved">Resolved</SelectItem>
                  <SelectItem value="closed">Closed</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label htmlFor="priority">Priority</Label>
              <Select value={updateData.priority} onValueChange={(value) => setUpdateData({ ...updateData, priority: value })}>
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
            <div className="space-y-2">
              <Label htmlFor="fraud_amount">Fraud Amount ($)</Label>
              <Input
                id="fraud_amount"
                type="number"
                placeholder="Enter fraud amount"
                value={updateData.fraud_amount}
                onChange={(e) => setUpdateData({ ...updateData, fraud_amount: e.target.value })}
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setUpdateDialogOpen(false)}>
              Cancel
            </Button>
            <Button
              onClick={() => {
                if (selectedCase) {
                  const payload: any = {};
                  if (updateData.status) payload.status = updateData.status;
                  if (updateData.priority) payload.priority = updateData.priority;
                  if (updateData.fraud_amount) payload.fraud_amount = parseFloat(updateData.fraud_amount);
                  updateMutation.mutate({ caseId: selectedCase, data: payload });
                }
              }}
            >
              Update
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Resolve Dialog */}
      <Dialog open={resolveDialogOpen} onOpenChange={setResolveDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Resolve Case</DialogTitle>
            <DialogDescription>
              Mark this case as resolved with a final disposition
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label htmlFor="disposition">Disposition</Label>
              <Select value={resolveData.disposition} onValueChange={(value) => setResolveData({ ...resolveData, disposition: value })}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="true_positive">True Positive (Confirmed Fraud)</SelectItem>
                  <SelectItem value="false_positive">False Positive (Not Fraud)</SelectItem>
                  <SelectItem value="unable_to_determine">Unable to Determine</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label htmlFor="fraud_amount_resolve">Fraud Amount ($)</Label>
              <Input
                id="fraud_amount_resolve"
                type="number"
                placeholder="Enter fraud amount"
                value={resolveData.fraud_amount}
                onChange={(e) => setResolveData({ ...resolveData, fraud_amount: e.target.value })}
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setResolveDialogOpen(false)}>
              Cancel
            </Button>
            <Button
              onClick={() => {
                if (selectedCase) {
                  const payload: any = { disposition: resolveData.disposition };
                  if (resolveData.fraud_amount) payload.fraud_amount = parseFloat(resolveData.fraud_amount);
                  resolveMutation.mutate({ caseId: selectedCase, data: payload });
                }
              }}
            >
              Resolve Case
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Case Detail Dialog */}
      {selectedCase && caseDetail && !assignDialogOpen && !updateDialogOpen && !noteDialogOpen && !resolveDialogOpen && (
        <Dialog open={!!selectedCase} onOpenChange={() => setSelectedCase(null)}>
          <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle>Case Details</DialogTitle>
              <DialogDescription>
                {caseDetail.case_number} • Created by {caseDetail.created_by}
              </DialogDescription>
            </DialogHeader>
            
            <Tabs defaultValue="details" className="w-full">
              <TabsList className="grid w-full grid-cols-3">
                <TabsTrigger value="details">Details</TabsTrigger>
                <TabsTrigger value="notes">Notes ({caseDetail.notes?.length || 0})</TabsTrigger>
                <TabsTrigger value="timeline">Timeline ({caseDetail.activities?.length || 0})</TabsTrigger>
              </TabsList>
              
              <TabsContent value="details" className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <Label>Case Number</Label>
                    <p className="text-sm mt-1 font-mono">{caseDetail.case_number}</p>
                  </div>
                  <div>
                    <Label>Case Type</Label>
                    <p className="text-sm mt-1 capitalize">{caseDetail.case_type.replace(/_/g, ' ')}</p>
                  </div>
                  <div>
                    <Label>Customer ID</Label>
                    <p className="text-sm mt-1 font-mono">{caseDetail.customer_id}</p>
                  </div>
                  <div>
                    <Label>Status</Label>
                    <p className="text-sm mt-1">
                      <Badge variant={getStatusVariant(caseDetail.status)}>
                        {caseDetail.status}
                      </Badge>
                    </p>
                  </div>
                  <div>
                    <Label>Priority</Label>
                    <p className="text-sm mt-1">
                      <Badge variant={getPriorityVariant(caseDetail.priority)} className="capitalize">
                        {caseDetail.priority}
                      </Badge>
                    </p>
                  </div>
                  {caseDetail.assigned_to && (
                    <div>
                      <Label>Assigned To</Label>
                      <p className="text-sm mt-1">{caseDetail.assigned_to}</p>
                    </div>
                  )}
                  {caseDetail.fraud_amount && (
                    <div>
                      <Label>Fraud Amount</Label>
                      <p className="text-sm mt-1 font-bold text-destructive">
                        ${parseFloat(caseDetail.fraud_amount.toString()).toLocaleString()}
                      </p>
                    </div>
                  )}
                  {caseDetail.disposition && (
                    <div>
                      <Label>Disposition</Label>
                      <p className="text-sm mt-1">
                        <Badge variant="secondary">{caseDetail.disposition}</Badge>
                      </p>
                    </div>
                  )}
                  <div>
                    <Label>Created At</Label>
                    <p className="text-sm mt-1">{new Date(caseDetail.created_at).toLocaleString()}</p>
                  </div>
                  <div>
                    <Label>Updated At</Label>
                    <p className="text-sm mt-1">{new Date(caseDetail.updated_at).toLocaleString()}</p>
                  </div>
                  {caseDetail.resolved_at && (
                    <div>
                      <Label>Resolved At</Label>
                      <p className="text-sm mt-1">{new Date(caseDetail.resolved_at).toLocaleString()}</p>
                    </div>
                  )}
                </div>
              </TabsContent>
              
              <TabsContent value="notes" className="space-y-4">
                <Button
                  size="sm"
                  onClick={() => setNoteDialogOpen(true)}
                >
                  <MessageSquare className="h-4 w-4 mr-2" />
                  Add Note
                </Button>
                
                <div className="space-y-3">
                  {caseDetail.notes?.map((note: any) => (
                    <Card key={note.note_id}>
                      <CardContent className="pt-4">
                        <p className="text-sm mb-2">{note.note_text}</p>
                        <p className="text-xs text-muted-foreground">
                          {note.created_by} • {new Date(note.created_at).toLocaleString()}
                        </p>
                      </CardContent>
                    </Card>
                  ))}
                  {(!caseDetail.notes || caseDetail.notes.length === 0) && (
                    <p className="text-sm text-muted-foreground text-center py-8">
                      No notes yet
                    </p>
                  )}
                </div>
              </TabsContent>
              
              <TabsContent value="timeline" className="space-y-4">
                <div className="space-y-3">
                  {caseDetail.activities?.map((activity: any) => (
                    <Card key={activity.activity_id}>
                      <CardContent className="pt-4">
                        <div className="flex items-start gap-3">
                          <div className="h-8 w-8 rounded-full bg-primary/10 flex items-center justify-center flex-shrink-0">
                            <FileText className="h-4 w-4 text-primary" />
                          </div>
                          <div className="flex-1">
                            <p className="text-sm font-medium">{activity.activity_description}</p>
                            <p className="text-xs text-muted-foreground mt-1">
                              {activity.performed_by} • {new Date(activity.performed_at).toLocaleString()}
                            </p>
                          </div>
                        </div>
                      </CardContent>
                    </Card>
                  ))}
                  {(!caseDetail.activities || caseDetail.activities.length === 0) && (
                    <p className="text-sm text-muted-foreground text-center py-8">
                      No activities yet
                    </p>
                  )}
                </div>
              </TabsContent>
            </Tabs>

            <DialogFooter className="flex gap-2">
              {caseDetail.status !== 'closed' && (
                <Button
                  variant="destructive"
                  onClick={() => closeMutation.mutate(selectedCase)}
                >
                  <XCircle className="h-4 w-4 mr-2" />
                  Close Case
                </Button>
              )}
              <Button variant="outline" onClick={() => setSelectedCase(null)}>
                Close
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      )}

      {/* Note Dialog */}
      <Dialog open={noteDialogOpen} onOpenChange={setNoteDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Add Note</DialogTitle>
            <DialogDescription>
              Add a note or comment about this case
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
                if (selectedCase && noteText) {
                  noteMutation.mutate({ caseId: selectedCase, noteText });
                }
              }}
              disabled={!noteText}
            >
              Add Note
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
