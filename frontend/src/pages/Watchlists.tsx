import { useState, useMemo } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { 
  getWatchlists, createWatchlistEntry, deleteWatchlistEntry, 
  updateWatchlistEntry, checkWatchlist, bulkImportWatchlist 
} from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger, DialogDescription } from '@/components/ui/dialog';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Textarea } from '@/components/ui/textarea';
import { Plus, Trash2, Shield, Search, Edit, Upload, Filter, AlertCircle, CheckCircle, XCircle } from 'lucide-react';
import { toast } from 'sonner';

export default function Watchlists() {
  const queryClient = useQueryClient();
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [isEditDialogOpen, setIsEditDialogOpen] = useState(false);
  const [isCheckDialogOpen, setIsCheckDialogOpen] = useState(false);
  const [isBulkImportDialogOpen, setIsBulkImportDialogOpen] = useState(false);
  const [editingEntry, setEditingEntry] = useState<any>(null);
  
  // Filters
  const [filterListType, setFilterListType] = useState<string>('all');
  const [filterEntityType, setFilterEntityType] = useState<string>('all');
  const [searchQuery, setSearchQuery] = useState('');
  
  // New entry state
  const [newEntry, setNewEntry] = useState({
    entity_type: 'phone',
    entity_value: '',
    list_type: 'blocklist',
    reason: '',
    created_by: 'admin',
  });

  // Edit entry state
  const [editEntry, setEditEntry] = useState({
    is_active: true,
    reason: '',
  });

  // Check state
  const [checkData, setCheckData] = useState({
    entity_type: 'phone',
    entity_value: '',
  });
  const [checkResult, setCheckResult] = useState<any>(null);

  // Bulk import state
  const [bulkImportText, setBulkImportText] = useState('');

  // Fetch watchlists with filters
  const params: any = { is_active: true };
  if (filterListType !== 'all') params.list_type = filterListType;
  if (filterEntityType !== 'all') params.entity_type = filterEntityType;

  const { data: watchlists, isLoading } = useQuery({
    queryKey: ['watchlists', params],
    queryFn: () => getWatchlists(params),
  });

  // Filter by search query
  const filteredWatchlists = useMemo(() => {
    if (!watchlists) return [];
    if (!searchQuery) return watchlists;
    
    const query = searchQuery.toLowerCase();
    return watchlists.filter((entry: any) => 
      entry.entity_value.toLowerCase().includes(query) ||
      entry.reason.toLowerCase().includes(query) ||
      entry.created_by.toLowerCase().includes(query)
    );
  }, [watchlists, searchQuery]);

  // Calculate statistics
  const stats = useMemo(() => {
    if (!watchlists) return { blocklist: 0, greylist: 0, whitelist: 0, total: 0 };
    
    return {
      blocklist: watchlists.filter((e: any) => e.list_type === 'blocklist').length,
      greylist: watchlists.filter((e: any) => e.list_type === 'greylist').length,
      whitelist: watchlists.filter((e: any) => e.list_type === 'whitelist').length,
      total: watchlists.length,
    };
  }, [watchlists]);

  const createMutation = useMutation({
    mutationFn: createWatchlistEntry,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['watchlists'] });
      toast.success('Watchlist entry created successfully');
      setIsDialogOpen(false);
      setNewEntry({
        entity_type: 'phone',
        entity_value: '',
        list_type: 'blocklist',
        reason: '',
        created_by: 'admin',
      });
    },
    onError: (error: any) => {
      toast.error(error.message || 'Failed to create entry');
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({ watchlistId, data }: any) => updateWatchlistEntry(watchlistId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['watchlists'] });
      toast.success('Watchlist entry updated successfully');
      setIsEditDialogOpen(false);
      setEditingEntry(null);
    },
    onError: (error: any) => {
      toast.error(error.message || 'Failed to update entry');
    },
  });

  const deleteMutation = useMutation({
    mutationFn: deleteWatchlistEntry,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['watchlists'] });
      toast.success('Entry removed from watchlist');
    },
    onError: (error: any) => {
      toast.error(error.message || 'Failed to delete entry');
    },
  });

  const checkMutation = useMutation({
    mutationFn: ({ entityType, entityValue }: any) => checkWatchlist(entityType, entityValue),
    onSuccess: (data) => {
      setCheckResult(data);
    },
    onError: (error: any) => {
      toast.error(error.message || 'Failed to check watchlist');
    },
  });

  const bulkImportMutation = useMutation({
    mutationFn: bulkImportWatchlist,
    onSuccess: (data: any) => {
      queryClient.invalidateQueries({ queryKey: ['watchlists'] });
      toast.success(`Imported ${data.created_count} entries successfully`);
      if (data.errors.length > 0) {
        toast.error(`${data.errors.length} entries failed to import`);
      }
      setIsBulkImportDialogOpen(false);
      setBulkImportText('');
    },
    onError: (error: any) => {
      toast.error(error.message || 'Failed to import entries');
    },
  });

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault();
    createMutation.mutate(newEntry);
  };

  const handleUpdate = (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingEntry) return;
    updateMutation.mutate({
      watchlistId: editingEntry.watchlist_id,
      data: editEntry,
    });
  };

  const handleCheck = (e: React.FormEvent) => {
    e.preventDefault();
    checkMutation.mutate(checkData);
  };

  const handleBulkImport = (e: React.FormEvent) => {
    e.preventDefault();
    
    try {
      const lines = bulkImportText.trim().split('\n');
      const entries = lines.map(line => {
        const [entityType, entityValue, listType, reason] = line.split(',').map(s => s.trim());
        return {
          entity_type: entityType || 'phone',
          entity_value: entityValue,
          list_type: listType || 'blocklist',
          reason: reason || 'Bulk import',
          created_by: 'admin',
        };
      }).filter(e => e.entity_value);

      if (entries.length === 0) {
        toast.error('No valid entries found');
        return;
      }

      bulkImportMutation.mutate(entries);
    } catch (error: any) {
      toast.error('Failed to parse CSV data');
    }
  };

  const openEditDialog = (entry: any) => {
    setEditingEntry(entry);
    setEditEntry({
      is_active: entry.is_active,
      reason: entry.reason,
    });
    setIsEditDialogOpen(true);
  };

  const getListTypeVariant = (listType: string) => {
    switch (listType) {
      case 'blocklist':
        return 'destructive';
      case 'greylist':
        return 'default';
      case 'whitelist':
        return 'secondary';
      default:
        return 'outline';
    }
  };

  const getListTypeColor = (listType: string) => {
    switch (listType) {
      case 'blocklist':
        return 'bg-red-500';
      case 'greylist':
        return 'bg-yellow-500';
      case 'whitelist':
        return 'bg-green-500';
      default:
        return 'bg-gray-500';
    }
  };

  if (isLoading) {
    return <div className="flex items-center justify-center h-96">Loading watchlists...</div>;
  }

  return (
    <div className="space-y-8">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-4xl font-bold mb-2">Watchlists</h1>
          <p className="text-muted-foreground">Manage blocked, monitored, and trusted entities</p>
        </div>

        <div className="flex gap-2">
          <Dialog open={isCheckDialogOpen} onOpenChange={setIsCheckDialogOpen}>
            <DialogTrigger asChild>
              <Button variant="outline" className="gap-2">
                <Search className="h-4 w-4" />
                Check Entity
              </Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>Check Watchlist</DialogTitle>
                <DialogDescription>
                  Check if an entity is on the watchlist
                </DialogDescription>
              </DialogHeader>
              <form onSubmit={handleCheck} className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="check_entity_type">Entity Type</Label>
                  <Select
                    value={checkData.entity_type}
                    onValueChange={(value) => setCheckData({ ...checkData, entity_type: value })}
                  >
                    <SelectTrigger id="check_entity_type">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="phone">Phone</SelectItem>
                      <SelectItem value="email">Email</SelectItem>
                      <SelectItem value="customer_id">Customer ID</SelectItem>
                      <SelectItem value="device_id">Device ID</SelectItem>
                      <SelectItem value="ip_address">IP Address</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="check_entity_value">Entity Value</Label>
                  <Input
                    id="check_entity_value"
                    value={checkData.entity_value}
                    onChange={(e) => setCheckData({ ...checkData, entity_value: e.target.value })}
                    placeholder="Enter value to check"
                    required
                  />
                </div>

                <Button type="submit" className="w-full" disabled={checkMutation.isPending}>
                  {checkMutation.isPending ? 'Checking...' : 'Check Watchlist'}
                </Button>

                {checkResult && (
                  <Card className={checkResult.found ? 'border-red-500' : 'border-green-500'}>
                    <CardContent className="pt-6">
                      <div className="flex items-center gap-2 mb-2">
                        {checkResult.found ? (
                          <XCircle className="h-5 w-5 text-red-500" />
                        ) : (
                          <CheckCircle className="h-5 w-5 text-green-500" />
                        )}
                        <span className="font-semibold">
                          {checkResult.found ? 'Found on Watchlist' : 'Not on Watchlist'}
                        </span>
                      </div>
                      {checkResult.found && (
                        <div className="text-sm space-y-1">
                          <p><strong>List Type:</strong> <Badge variant={getListTypeVariant(checkResult.list_type)}>{checkResult.list_type}</Badge></p>
                          <p><strong>Reason:</strong> {checkResult.reason}</p>
                        </div>
                      )}
                    </CardContent>
                  </Card>
                )}
              </form>
            </DialogContent>
          </Dialog>

          <Dialog open={isBulkImportDialogOpen} onOpenChange={setIsBulkImportDialogOpen}>
            <DialogTrigger asChild>
              <Button variant="outline" className="gap-2">
                <Upload className="h-4 w-4" />
                Bulk Import
              </Button>
            </DialogTrigger>
            <DialogContent className="max-w-2xl">
              <DialogHeader>
                <DialogTitle>Bulk Import Watchlist Entries</DialogTitle>
                <DialogDescription>
                  Import multiple entries using CSV format: entity_type, entity_value, list_type, reason
                </DialogDescription>
              </DialogHeader>
              <form onSubmit={handleBulkImport} className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="bulk_data">CSV Data</Label>
                  <Textarea
                    id="bulk_data"
                    value={bulkImportText}
                    onChange={(e) => setBulkImportText(e.target.value)}
                    placeholder="phone, +251912345678, blocklist, Fraud detected&#10;email, fraud@example.com, blocklist, Known scammer&#10;ip_address, 192.168.1.100, greylist, Suspicious activity"
                    className="font-mono text-sm min-h-[200px]"
                    required
                  />
                  <p className="text-xs text-muted-foreground">
                    Format: entity_type, entity_value, list_type, reason (one per line)
                  </p>
                </div>

                <Button type="submit" className="w-full" disabled={bulkImportMutation.isPending}>
                  {bulkImportMutation.isPending ? 'Importing...' : 'Import Entries'}
                </Button>
              </form>
            </DialogContent>
          </Dialog>

          <Dialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
            <DialogTrigger asChild>
              <Button className="bg-gradient-primary gap-2">
                <Plus className="h-4 w-4" />
                Add Entry
              </Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>Add Watchlist Entry</DialogTitle>
                <DialogDescription>
                  Add a new entity to the watchlist
                </DialogDescription>
              </DialogHeader>
              <form onSubmit={handleCreate} className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="entity_type">Entity Type</Label>
                  <Select
                    value={newEntry.entity_type}
                    onValueChange={(value) => setNewEntry({ ...newEntry, entity_type: value })}
                  >
                    <SelectTrigger id="entity_type">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="phone">Phone</SelectItem>
                      <SelectItem value="email">Email</SelectItem>
                      <SelectItem value="customer_id">Customer ID</SelectItem>
                      <SelectItem value="device_id">Device ID</SelectItem>
                      <SelectItem value="ip_address">IP Address</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="entity_value">Entity Value</Label>
                  <Input
                    id="entity_value"
                    value={newEntry.entity_value}
                    onChange={(e) => setNewEntry({ ...newEntry, entity_value: e.target.value })}
                    placeholder="Enter entity value"
                    required
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="list_type">List Type</Label>
                  <Select
                    value={newEntry.list_type}
                    onValueChange={(value) => setNewEntry({ ...newEntry, list_type: value })}
                  >
                    <SelectTrigger id="list_type">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="blocklist">Blocklist (Block Access)</SelectItem>
                      <SelectItem value="greylist">Greylist (Monitor)</SelectItem>
                      <SelectItem value="whitelist">Whitelist (Trusted)</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="reason">Reason</Label>
                  <Input
                    id="reason"
                    value={newEntry.reason}
                    onChange={(e) => setNewEntry({ ...newEntry, reason: e.target.value })}
                    placeholder="Reason for watchlist entry"
                    required
                  />
                </div>

                <Button type="submit" className="w-full bg-gradient-primary" disabled={createMutation.isPending}>
                  {createMutation.isPending ? 'Creating...' : 'Add to Watchlist'}
                </Button>
              </form>
            </DialogContent>
          </Dialog>
        </div>
      </div>

      {/* Statistics */}
      <div className="grid gap-4 md:grid-cols-4">
        <Card className="shadow-card">
          <CardHeader className="pb-3">
            <CardTitle className="text-sm font-medium">Total Entries</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats.total}</div>
          </CardContent>
        </Card>
        <Card className="shadow-card">
          <CardHeader className="pb-3">
            <CardTitle className="text-sm font-medium">Blocklist</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-red-600">{stats.blocklist}</div>
          </CardContent>
        </Card>
        <Card className="shadow-card">
          <CardHeader className="pb-3">
            <CardTitle className="text-sm font-medium">Greylist</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-yellow-600">{stats.greylist}</div>
          </CardContent>
        </Card>
        <Card className="shadow-card">
          <CardHeader className="pb-3">
            <CardTitle className="text-sm font-medium">Whitelist</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-green-600">{stats.whitelist}</div>
          </CardContent>
        </Card>
      </div>

      {/* Filters */}
      <Card className="shadow-card">
        <CardHeader>
          <CardTitle className="text-lg flex items-center gap-2">
            <Filter className="h-5 w-5" />
            Filters
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="space-y-2">
              <Label htmlFor="search">Search</Label>
              <Input
                id="search"
                placeholder="Search by value, reason, or creator..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="filter_list_type">List Type</Label>
              <Select value={filterListType} onValueChange={setFilterListType}>
                <SelectTrigger id="filter_list_type">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Types</SelectItem>
                  <SelectItem value="blocklist">Blocklist</SelectItem>
                  <SelectItem value="greylist">Greylist</SelectItem>
                  <SelectItem value="whitelist">Whitelist</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label htmlFor="filter_entity_type">Entity Type</Label>
              <Select value={filterEntityType} onValueChange={setFilterEntityType}>
                <SelectTrigger id="filter_entity_type">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Types</SelectItem>
                  <SelectItem value="phone">Phone</SelectItem>
                  <SelectItem value="email">Email</SelectItem>
                  <SelectItem value="customer_id">Customer ID</SelectItem>
                  <SelectItem value="device_id">Device ID</SelectItem>
                  <SelectItem value="ip_address">IP Address</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Watchlist Entries */}
      <div className="grid gap-4">
        {filteredWatchlists?.map((entry: any) => (
          <Card key={entry.watchlist_id} className="shadow-card">
            <CardHeader>
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-3 flex-1">
                  <div className={`h-12 w-12 rounded-lg ${getListTypeColor(entry.list_type)} flex items-center justify-center`}>
                    <Shield className="h-6 w-6 text-white" />
                  </div>
                  <div className="flex-1">
                    <div className="flex items-center gap-2">
                      <CardTitle className="text-lg">{entry.entity_value}</CardTitle>
                      <Badge variant="outline" className="text-xs">
                        {entry.entity_type?.replace('_', ' ').toUpperCase()}
                      </Badge>
                    </div>
                    <p className="text-sm text-muted-foreground mt-1">{entry.reason}</p>
                  </div>
                </div>
                <div className="flex gap-2 items-center">
                  <Badge variant={getListTypeVariant(entry.list_type)}>{entry.list_type}</Badge>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => openEditDialog(entry)}
                  >
                    <Edit className="h-4 w-4" />
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => {
                      if (confirm(`Remove ${entry.entity_value} from watchlist?`)) {
                        deleteMutation.mutate(entry.watchlist_id);
                      }
                    }}
                    disabled={deleteMutation.isPending}
                  >
                    <Trash2 className="h-4 w-4" />
                  </Button>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              <p className="text-xs text-muted-foreground">
                Added {new Date(entry.created_at).toLocaleString()} by {entry.created_by}
              </p>
            </CardContent>
          </Card>
        ))}
      </div>

      {filteredWatchlists?.length === 0 && (
        <Card className="shadow-card">
          <CardContent className="flex flex-col items-center justify-center py-16">
            <Shield className="h-16 w-16 text-muted-foreground mb-4" />
            <h3 className="text-xl font-semibold mb-2">No watchlist entries found</h3>
            <p className="text-muted-foreground mb-4">
              {searchQuery || filterListType !== 'all' || filterEntityType !== 'all'
                ? 'Try adjusting your filters'
                : 'Add entities to monitor or block'}
            </p>
          </CardContent>
        </Card>
      )}

      {/* Edit Dialog */}
      <Dialog open={isEditDialogOpen} onOpenChange={setIsEditDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Edit Watchlist Entry</DialogTitle>
            <DialogDescription>
              Update reason or deactivate entry
            </DialogDescription>
          </DialogHeader>
          {editingEntry && (
            <form onSubmit={handleUpdate} className="space-y-4">
              <div className="space-y-2">
                <Label>Entity</Label>
                <Input value={editingEntry.entity_value} disabled />
              </div>

              <div className="space-y-2">
                <Label htmlFor="edit_reason">Reason</Label>
                <Input
                  id="edit_reason"
                  value={editEntry.reason}
                  onChange={(e) => setEditEntry({ ...editEntry, reason: e.target.value })}
                  placeholder="Update reason"
                />
              </div>

              <div className="flex items-center space-x-2">
                <input
                  type="checkbox"
                  id="edit_is_active"
                  checked={editEntry.is_active}
                  onChange={(e) => setEditEntry({ ...editEntry, is_active: e.target.checked })}
                  className="h-4 w-4"
                />
                <Label htmlFor="edit_is_active" className="cursor-pointer">
                  Active
                </Label>
              </div>

              <Button type="submit" className="w-full" disabled={updateMutation.isPending}>
                {updateMutation.isPending ? 'Updating...' : 'Update Entry'}
              </Button>
            </form>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}
