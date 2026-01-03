import { useState, useEffect } from "react";
import { 
  getOTAConnections, createOTAConnection, updateOTAConnection, deleteOTAConnection, syncOTAConnection, 
  getCalendarExportToken,
  getCalendarImports, createCalendarImport, deleteCalendarImport, syncCalendarImport
} from "../lib/api";
import { toast } from "sonner";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { Badge } from "../components/ui/badge";
import { Switch } from "../components/ui/switch";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "../components/ui/select";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "../components/ui/dialog";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "../components/ui/alert-dialog";
import { Plus, Link2, RefreshCw, Trash2, Check, AlertCircle, Copy, Calendar, CheckCircle, Download, Upload, ExternalLink } from "lucide-react";
import { FaAirbnb } from "react-icons/fa";
import { SiExpedia, SiTripadvisor } from "react-icons/si";
import { MdHotel, MdFlight, MdTravelExplore } from "react-icons/md";

const platforms = [
  { id: "airbnb", name: "Airbnb", icon: FaAirbnb, color: "text-rose-500", bgColor: "bg-rose-100" },
  { id: "booking", name: "Booking.com", icon: MdHotel, color: "text-blue-600", bgColor: "bg-blue-100" },
  { id: "vrbo", name: "VRBO", icon: MdTravelExplore, color: "text-indigo-600", bgColor: "bg-indigo-100" },
  { id: "google", name: "Google Calendar", icon: Calendar, color: "text-green-600", bgColor: "bg-green-100" },
  { id: "tripadvisor", name: "TripAdvisor", icon: SiTripadvisor, color: "text-emerald-600", bgColor: "bg-emerald-100" },
  { id: "expedia", name: "Expedia", icon: SiExpedia, color: "text-yellow-600", bgColor: "bg-yellow-100" },
  { id: "other", name: "Other", icon: Link2, color: "text-gray-600", bgColor: "bg-gray-100" },
];

const OTAConnections = () => {
  const [connections, setConnections] = useState([]);
  const [calendarImports, setCalendarImports] = useState([]);
  const [loading, setLoading] = useState(true);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [importDialogOpen, setImportDialogOpen] = useState(false);
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [deleteImportDialogOpen, setDeleteImportDialogOpen] = useState(false);
  const [selectedConnection, setSelectedConnection] = useState(null);
  const [selectedImport, setSelectedImport] = useState(null);
  const [syncing, setSyncing] = useState(null);
  const [syncingImport, setSyncingImport] = useState(null);
  const [calendarUrl, setCalendarUrl] = useState("");
  const [calendarLoading, setCalendarLoading] = useState(false);
  const [copied, setCopied] = useState(false);
  const [formData, setFormData] = useState({
    platform: "",
    api_key: "",
    property_id: "",
    is_active: true
  });
  const [importFormData, setImportFormData] = useState({
    url: "",
    platform: "other",
    name: ""
  });

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
      await Promise.all([
        fetchConnections(),
        fetchCalendarUrl(),
        fetchCalendarImports()
      ]);
    } finally {
      setLoading(false);
    }
  };

  const fetchConnections = async () => {
    try {
      const response = await getOTAConnections();
      setConnections(response.data);
    } catch (error) {
      console.error("Failed to load OTA connections");
    }
  };

  const fetchCalendarUrl = async () => {
    setCalendarLoading(true);
    try {
      const response = await getCalendarExportToken();
      setCalendarUrl(response.data.calendar_url);
    } catch (error) {
      console.error("Failed to get calendar URL");
    } finally {
      setCalendarLoading(false);
    }
  };

  const fetchCalendarImports = async () => {
    try {
      const response = await getCalendarImports();
      setCalendarImports(response.data);
    } catch (error) {
      console.error("Failed to load calendar imports");
    }
  };

  const copyCalendarUrl = async () => {
    try {
      await navigator.clipboard.writeText(calendarUrl);
      setCopied(true);
      toast.success("Calendar link copied to clipboard!");
      setTimeout(() => setCopied(false), 3000);
    } catch (error) {
      toast.error("Failed to copy link");
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      if (selectedConnection) {
        await updateOTAConnection(selectedConnection.id, formData);
        toast.success("Connection updated successfully");
      } else {
        await createOTAConnection(formData);
        toast.success("Connection added successfully");
      }
      fetchConnections();
      setDialogOpen(false);
      resetForm();
    } catch (error) {
      toast.error(error.response?.data?.detail || "Failed to save connection");
    }
  };

  const handleImportSubmit = async (e) => {
    e.preventDefault();
    if (!importFormData.url) {
      toast.error("Please enter a calendar URL");
      return;
    }
    try {
      const response = await createCalendarImport(importFormData);
      toast.success("Calendar added! Click Sync to import events.");
      setCalendarImports([...calendarImports, response.data]);
      setImportDialogOpen(false);
      resetImportForm();
    } catch (error) {
      toast.error(error.response?.data?.detail || "Failed to add calendar");
    }
  };

  const handleSyncImport = async (importItem) => {
    setSyncingImport(importItem.id);
    try {
      const response = await syncCalendarImport(importItem.id);
      toast.success(response.data.message);
      fetchCalendarImports();
    } catch (error) {
      toast.error(error.response?.data?.detail || "Failed to sync calendar");
    } finally {
      setSyncingImport(null);
    }
  };

  const handleDeleteImport = async () => {
    try {
      await deleteCalendarImport(selectedImport.id);
      toast.success("Calendar removed");
      setCalendarImports(calendarImports.filter(i => i.id !== selectedImport.id));
    } catch (error) {
      toast.error("Failed to remove calendar");
    } finally {
      setDeleteImportDialogOpen(false);
      setSelectedImport(null);
    }
  };

  const handleSync = async (connection) => {
    setSyncing(connection.id);
    try {
      await syncOTAConnection(connection.id);
      toast.success(`Synced with ${connection.platform}`);
      fetchConnections();
    } catch (error) {
      toast.error("Sync failed");
    } finally {
      setSyncing(null);
    }
  };

  const handleDelete = async () => {
    try {
      await deleteOTAConnection(selectedConnection.id);
      toast.success("Connection removed");
      fetchConnections();
    } catch (error) {
      toast.error("Failed to remove connection");
    } finally {
      setDeleteDialogOpen(false);
      setSelectedConnection(null);
    }
  };

  const handleToggleActive = async (connection) => {
    try {
      await updateOTAConnection(connection.id, { 
        ...connection, 
        is_active: !connection.is_active 
      });
      toast.success(connection.is_active ? "Connection paused" : "Connection activated");
      fetchConnections();
    } catch (error) {
      toast.error("Failed to update connection");
    }
  };

  const resetForm = () => {
    setSelectedConnection(null);
    setFormData({
      platform: "",
      api_key: "",
      property_id: "",
      is_active: true
    });
  };

  const resetImportForm = () => {
    setImportFormData({
      url: "",
      platform: "other",
      name: ""
    });
  };

  const handleEdit = (connection) => {
    setSelectedConnection(connection);
    setFormData({
      platform: connection.platform,
      api_key: connection.api_key || "",
      property_id: connection.property_id || "",
      is_active: connection.is_active
    });
    setDialogOpen(true);
  };

  const getPlatformInfo = (platformId) => {
    return platforms.find(p => p.id === platformId) || { name: platformId, icon: Link2, color: "text-muted-foreground", bgColor: "bg-gray-100" };
  };

  const connectedPlatforms = connections.map(c => c.platform);
  const availablePlatforms = platforms.filter(p => !connectedPlatforms.includes(p.id) && p.id !== "other");

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6" data-testid="ota-connections-page">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">OTA Connections</h1>
          <p className="text-muted-foreground mt-1">
            Sync your calendar with booking platforms
          </p>
        </div>
      </div>

      {/* Export Calendar Card */}
      <Card className="border-primary/20 bg-gradient-to-br from-primary/5 to-transparent">
        <CardHeader>
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-xl bg-primary/10 flex items-center justify-center">
              <Upload className="h-6 w-6 text-primary" />
            </div>
            <div>
              <CardTitle className="flex items-center gap-2">
                Export Your Calendar
                <Badge variant="secondary" className="text-xs">Share with OTAs</Badge>
              </CardTitle>
              <CardDescription>
                Copy this link and paste it into OTA platforms to share your bookings
              </CardDescription>
            </div>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex gap-2">
            <Input
              value={calendarUrl}
              readOnly
              placeholder={calendarLoading ? "Loading..." : "Calendar URL will appear here"}
              className="font-mono text-sm bg-muted/50"
              data-testid="calendar-url-input"
            />
            <Button
              onClick={copyCalendarUrl}
              disabled={!calendarUrl || calendarLoading}
              className="gap-2 min-w-[120px]"
              data-testid="copy-calendar-btn"
            >
              {copied ? (
                <>
                  <CheckCircle className="h-4 w-4" />
                  Copied!
                </>
              ) : (
                <>
                  <Copy className="h-4 w-4" />
                  Copy Link
                </>
              )}
            </Button>
          </div>
          
          <div className="flex flex-wrap gap-2">
            <Badge variant="secondary" className="gap-1">
              <Check className="h-3 w-3" />
              Works with Airbnb
            </Badge>
            <Badge variant="secondary" className="gap-1">
              <Check className="h-3 w-3" />
              Works with Booking.com
            </Badge>
            <Badge variant="secondary" className="gap-1">
              <Check className="h-3 w-3" />
              Works with VRBO
            </Badge>
          </div>
        </CardContent>
      </Card>

      {/* Import Calendar Card */}
      <Card className="border-blue-200 bg-gradient-to-br from-blue-50/50 to-transparent dark:from-blue-950/20">
        <CardHeader>
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-12 h-12 rounded-xl bg-blue-100 dark:bg-blue-900/30 flex items-center justify-center">
                <Download className="h-6 w-6 text-blue-600" />
              </div>
              <div>
                <CardTitle className="flex items-center gap-2">
                  Import External Calendars
                  <Badge className="bg-blue-100 text-blue-700 text-xs">Two-way Sync</Badge>
                </CardTitle>
                <CardDescription>
                  Import calendars from OTAs to block dates and prevent double bookings
                </CardDescription>
              </div>
            </div>
            <Dialog open={importDialogOpen} onOpenChange={setImportDialogOpen}>
              <DialogTrigger asChild>
                <Button className="rounded-full gap-2" data-testid="add-import-btn">
                  <Plus className="h-4 w-4" />
                  Import Calendar
                </Button>
              </DialogTrigger>
              <DialogContent className="max-w-md">
                <DialogHeader>
                  <DialogTitle>Import External Calendar</DialogTitle>
                </DialogHeader>
                <form onSubmit={handleImportSubmit} className="space-y-4 mt-4">
                  <div className="space-y-2">
                    <Label htmlFor="import-url">Calendar URL (iCal/ICS)</Label>
                    <Input
                      id="import-url"
                      value={importFormData.url}
                      onChange={(e) => setImportFormData({ ...importFormData, url: e.target.value })}
                      placeholder="https://www.airbnb.com/calendar/ical/..."
                      data-testid="import-url-input"
                    />
                    <p className="text-xs text-muted-foreground">
                      Paste the iCal export URL from your OTA platform
                    </p>
                  </div>
                  <div className="space-y-2">
                    <Label>Platform</Label>
                    <Select
                      value={importFormData.platform}
                      onValueChange={(value) => setImportFormData({ ...importFormData, platform: value })}
                    >
                      <SelectTrigger data-testid="import-platform-select">
                        <SelectValue placeholder="Select platform" />
                      </SelectTrigger>
                      <SelectContent>
                        {platforms.map(p => (
                          <SelectItem key={p.id} value={p.id}>
                            <div className="flex items-center gap-2">
                              <p.icon className={`h-4 w-4 ${p.color}`} />
                              {p.name}
                            </div>
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="import-name">Display Name (Optional)</Label>
                    <Input
                      id="import-name"
                      value={importFormData.name}
                      onChange={(e) => setImportFormData({ ...importFormData, name: e.target.value })}
                      placeholder="e.g., My Airbnb Listing"
                    />
                  </div>
                  <div className="flex justify-end gap-3 pt-4">
                    <Button type="button" variant="outline" onClick={() => setImportDialogOpen(false)}>
                      Cancel
                    </Button>
                    <Button type="submit" disabled={!importFormData.url} data-testid="import-submit-btn">
                      Add Calendar
                    </Button>
                  </div>
                </form>
              </DialogContent>
            </Dialog>
          </div>
        </CardHeader>
        <CardContent>
          {calendarImports.length === 0 ? (
            <div className="text-center py-8 text-muted-foreground">
              <Download className="h-10 w-10 mx-auto mb-3 opacity-50" />
              <p className="font-medium">No calendars imported yet</p>
              <p className="text-sm mt-1">Import calendars from Airbnb, Booking.com, etc. to sync dates</p>
            </div>
          ) : (
            <div className="space-y-3">
              {calendarImports.map((importItem) => {
                const platform = getPlatformInfo(importItem.platform);
                const Icon = platform.icon;
                return (
                  <div 
                    key={importItem.id} 
                    className="flex items-center justify-between p-4 rounded-lg border bg-card hover:shadow-sm transition-shadow"
                    data-testid={`import-item-${importItem.id}`}
                  >
                    <div className="flex items-center gap-3">
                      <div className={`w-10 h-10 rounded-lg ${platform.bgColor} flex items-center justify-center`}>
                        <Icon className={`h-5 w-5 ${platform.color}`} />
                      </div>
                      <div>
                        <p className="font-medium">{importItem.name}</p>
                        <div className="flex items-center gap-2 text-sm text-muted-foreground">
                          {importItem.last_sync ? (
                            <>
                              <span>{importItem.events_count} events</span>
                              <span>•</span>
                              <span>Synced {new Date(importItem.last_sync).toLocaleDateString()}</span>
                            </>
                          ) : (
                            <span>Not synced yet</span>
                          )}
                        </div>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      {importItem.last_sync_status === "success" && (
                        <Badge variant="secondary" className="bg-green-100 text-green-700 gap-1">
                          <Check className="h-3 w-3" />
                          Synced
                        </Badge>
                      )}
                      {importItem.last_sync_status?.startsWith("error") && (
                        <Badge variant="destructive" className="gap-1">
                          <AlertCircle className="h-3 w-3" />
                          Error
                        </Badge>
                      )}
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => handleSyncImport(importItem)}
                        disabled={syncingImport === importItem.id}
                        data-testid={`sync-import-${importItem.id}`}
                      >
                        <RefreshCw className={`h-4 w-4 mr-1 ${syncingImport === importItem.id ? 'animate-spin' : ''}`} />
                        Sync
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        className="text-destructive hover:text-destructive"
                        onClick={() => { setSelectedImport(importItem); setDeleteImportDialogOpen(true); }}
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </CardContent>
      </Card>

      {/* How it Works */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">How Calendar Sync Works</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid md:grid-cols-2 gap-6">
            <div className="space-y-3">
              <h4 className="font-medium flex items-center gap-2">
                <Upload className="h-4 w-4 text-primary" />
                Export (Share your bookings)
              </h4>
              <ol className="text-sm text-muted-foreground space-y-2 pl-6">
                <li>1. Copy your calendar link above</li>
                <li>2. Go to Airbnb/Booking.com calendar settings</li>
                <li>3. Find "Import Calendar" and paste the link</li>
                <li>4. Your Booksetu bookings will show as blocked</li>
              </ol>
            </div>
            <div className="space-y-3">
              <h4 className="font-medium flex items-center gap-2">
                <Download className="h-4 w-4 text-blue-600" />
                Import (Get OTA bookings)
              </h4>
              <ol className="text-sm text-muted-foreground space-y-2 pl-6">
                <li>1. Go to your OTA's calendar settings</li>
                <li>2. Find "Export Calendar" and copy the iCal URL</li>
                <li>3. Click "Import Calendar" above and paste</li>
                <li>4. Click Sync to fetch blocked dates</li>
              </ol>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* API Connections Section (kept for advanced users) */}
      <Card className="bg-muted/30">
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-lg flex items-center gap-2">
                Advanced: API Connections
                <Badge variant="outline" className="text-xs">Optional</Badge>
              </CardTitle>
              <CardDescription>
                For real-time two-way sync using platform APIs (requires API keys)
              </CardDescription>
            </div>
            <Dialog open={dialogOpen} onOpenChange={(open) => { setDialogOpen(open); if (!open) resetForm(); }}>
              <DialogTrigger asChild>
                <Button variant="outline" size="sm" className="gap-2" data-testid="add-ota-btn">
                  <Plus className="h-4 w-4" />
                  Add API
                </Button>
              </DialogTrigger>
              <DialogContent className="max-w-md">
                <DialogHeader>
                  <DialogTitle>{selectedConnection ? "Edit Connection" : "Connect Platform API"}</DialogTitle>
                </DialogHeader>
                <form onSubmit={handleSubmit} className="space-y-4 mt-4">
                  {!selectedConnection && (
                    <div className="space-y-2">
                      <Label>Platform</Label>
                      <div className="grid grid-cols-2 gap-3">
                        {availablePlatforms.slice(0, 6).map(platform => {
                          const Icon = platform.icon;
                          return (
                            <button
                              key={platform.id}
                              type="button"
                              onClick={() => setFormData({ ...formData, platform: platform.id })}
                              className={`p-4 rounded-lg border-2 transition-all ${
                                formData.platform === platform.id 
                                  ? "border-primary bg-primary/5" 
                                  : "border-border hover:border-muted-foreground"
                              }`}
                            >
                              <Icon className={`h-8 w-8 mx-auto mb-2 ${platform.color}`} />
                              <p className="text-sm font-medium">{platform.name}</p>
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  )}
                  <div className="space-y-2">
                    <Label htmlFor="api_key">API Key</Label>
                    <Input
                      id="api_key"
                      type="password"
                      value={formData.api_key}
                      onChange={(e) => setFormData({ ...formData, api_key: e.target.value })}
                      placeholder="Enter API key"
                      data-testid="ota-api-key-input"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="property_id">Property ID</Label>
                    <Input
                      id="property_id"
                      value={formData.property_id}
                      onChange={(e) => setFormData({ ...formData, property_id: e.target.value })}
                      placeholder="Your listing ID on the platform"
                    />
                  </div>
                  <div className="flex justify-end gap-3 pt-4">
                    <Button type="button" variant="outline" onClick={() => setDialogOpen(false)}>
                      Cancel
                    </Button>
                    <Button type="submit" disabled={!selectedConnection && !formData.platform} data-testid="ota-submit-btn">
                      {selectedConnection ? "Update" : "Connect"}
                    </Button>
                  </div>
                </form>
              </DialogContent>
            </Dialog>
          </div>
        </CardHeader>
        {connections.length > 0 && (
          <CardContent>
            <div className="space-y-3">
              {connections.map((connection) => {
                const platform = getPlatformInfo(connection.platform);
                const Icon = platform.icon;
                return (
                  <div key={connection.id} className="flex items-center justify-between p-3 rounded-lg border">
                    <div className="flex items-center gap-3">
                      <Icon className={`h-5 w-5 ${platform.color}`} />
                      <div>
                        <p className="font-medium">{platform.name}</p>
                        <p className="text-xs text-muted-foreground">{connection.property_id || "No property ID"}</p>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <Switch
                        checked={connection.is_active}
                        onCheckedChange={() => handleToggleActive(connection)}
                      />
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => handleSync(connection)}
                        disabled={syncing === connection.id}
                      >
                        <RefreshCw className={`h-4 w-4 ${syncing === connection.id ? 'animate-spin' : ''}`} />
                      </Button>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => handleEdit(connection)}
                      >
                        Edit
                      </Button>
                      <Button
                        variant="ghost"
                        size="sm"
                        className="text-destructive"
                        onClick={() => { setSelectedConnection(connection); setDeleteDialogOpen(true); }}
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </div>
                );
              })}
            </div>
          </CardContent>
        )}
      </Card>

      {/* Delete Import Confirmation */}
      <AlertDialog open={deleteImportDialogOpen} onOpenChange={setDeleteImportDialogOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Remove Imported Calendar</AlertDialogTitle>
            <AlertDialogDescription>
              This will remove the imported calendar and all its synced events. You can re-import anytime.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleDeleteImport} className="bg-destructive text-destructive-foreground">
              Remove
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      {/* Delete Connection Confirmation */}
      <AlertDialog open={deleteDialogOpen} onOpenChange={setDeleteDialogOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Remove Connection</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to disconnect from {getPlatformInfo(selectedConnection?.platform).name}? 
              You can reconnect anytime.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleDelete} className="bg-destructive text-destructive-foreground">
              Remove
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
};

export default OTAConnections;
