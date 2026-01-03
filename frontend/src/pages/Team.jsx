import { useState, useEffect } from "react";
import { getTeamMembers, getProperties, addTeamMember, removeTeamMember, getMyTeamAccess } from "../lib/api";
import { useAuth } from "../contexts/AuthContext";
import { toast } from "sonner";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { Badge } from "../components/ui/badge";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogTrigger,
} from "../components/ui/dialog";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "../components/ui/select";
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
import {
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from "../components/ui/tabs";
import { Plus, Users, UserPlus, Trash2, Building2, Crown, Mail, Shield } from "lucide-react";
import { Link } from "react-router-dom";

const Team = () => {
  const [teamMembers, setTeamMembers] = useState([]);
  const [teamAccess, setTeamAccess] = useState([]);
  const [properties, setProperties] = useState([]);
  const [teamInfo, setTeamInfo] = useState({ limit: 0, can_add_more: false });
  const [loading, setLoading] = useState(true);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [removeConfirmId, setRemoveConfirmId] = useState(null);
  const { user } = useAuth();
  
  const [formData, setFormData] = useState({
    email: "",
    property_id: ""
  });

  const isPro = user?.subscription_plan === "professional";

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [teamRes, propertiesRes, accessRes] = await Promise.all([
        getTeamMembers(),
        getProperties(),
        getMyTeamAccess()
      ]);
      
      setTeamMembers(teamRes.data.team_members || []);
      setTeamInfo({
        limit: teamRes.data.limit,
        can_add_more: teamRes.data.can_add_more
      });
      setProperties(propertiesRes.data.properties || []);
      setTeamAccess(accessRes.data.team_access || []);
    } catch (error) {
      toast.error("Failed to load team data");
    } finally {
      setLoading(false);
    }
  };

  const handleAddMember = async (e) => {
    e.preventDefault();
    try {
      await addTeamMember(formData);
      toast.success("Team member added successfully");
      fetchData();
      setDialogOpen(false);
      setFormData({ email: "", property_id: "" });
    } catch (error) {
      toast.error(error.response?.data?.detail || "Failed to add team member");
    }
  };

  const handleRemoveMember = async (memberId) => {
    try {
      await removeTeamMember(memberId);
      toast.success("Team member removed");
      fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || "Failed to remove team member");
    }
    setRemoveConfirmId(null);
  };

  const activeMembers = teamMembers.filter(m => m.status === "active");

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6" data-testid="team-page">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Team</h1>
          <p className="text-muted-foreground mt-1">
            Manage admin users for your properties
          </p>
        </div>
        <div className="flex items-center gap-3">
          {!isPro && (
            <Link to="/subscription">
              <Button variant="outline" className="gap-2">
                <Crown className="h-4 w-4 text-yellow-500" />
                Upgrade to Add Team
              </Button>
            </Link>
          )}
          {isPro && (
            <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
              <DialogTrigger asChild>
                <Button className="rounded-full gap-2" data-testid="add-team-member-btn">
                  <UserPlus className="h-4 w-4" />
                  Add Team Member
                </Button>
              </DialogTrigger>
              <DialogContent>
                <DialogHeader>
                  <DialogTitle>Add Team Member</DialogTitle>
                  <DialogDescription>
                    Add an existing Booksetu user as an admin for your property. They can manage bookings and guests.
                  </DialogDescription>
                </DialogHeader>
                <form onSubmit={handleAddMember} className="space-y-4 mt-4">
                  <div className="space-y-2">
                    <Label htmlFor="property">Property</Label>
                    <Select
                      value={formData.property_id}
                      onValueChange={(value) => setFormData({ ...formData, property_id: value })}
                      required
                    >
                      <SelectTrigger data-testid="team-property-select">
                        <SelectValue placeholder="Select property" />
                      </SelectTrigger>
                      <SelectContent>
                        {properties.map(property => (
                          <SelectItem key={property.id} value={property.id}>
                            {property.name}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  
                  <div className="space-y-2">
                    <Label htmlFor="email">User Email</Label>
                    <Input
                      id="email"
                      type="email"
                      value={formData.email}
                      onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                      placeholder="admin@example.com"
                      required
                      data-testid="team-member-email"
                    />
                    <p className="text-xs text-muted-foreground">
                      The user must already have a Booksetu account
                    </p>
                  </div>

                  <div className="bg-muted/50 rounded-lg p-3">
                    <div className="flex items-center gap-2 text-sm font-medium mb-2">
                      <Shield className="h-4 w-4 text-primary" />
                      Admin Permissions
                    </div>
                    <ul className="text-xs text-muted-foreground space-y-1">
                      <li>✓ View and manage bookings</li>
                      <li>✓ View and manage guests</li>
                      <li>✗ Cannot access billing or settings</li>
                      <li>✗ Cannot add/remove other team members</li>
                    </ul>
                  </div>

                  <div className="flex justify-end gap-3 pt-4">
                    <Button type="button" variant="outline" onClick={() => setDialogOpen(false)}>
                      Cancel
                    </Button>
                    <Button type="submit" data-testid="add-member-submit">
                      Add Member
                    </Button>
                  </div>
                </form>
              </DialogContent>
            </Dialog>
          )}
        </div>
      </div>

      {/* Upgrade Banner for Basic users */}
      {!isPro && (
        <Card className="bg-gradient-to-r from-yellow-50 to-orange-50 border-yellow-200">
          <CardContent className="p-4 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <Crown className="h-6 w-6 text-yellow-600" />
              <div>
                <p className="font-medium text-yellow-800">Unlock Team Management</p>
                <p className="text-sm text-yellow-700">
                  Upgrade to Professional to add admin users who can help manage your properties.
                </p>
              </div>
            </div>
            <Link to="/subscription">
              <Button className="bg-yellow-600 hover:bg-yellow-700">
                Upgrade Now
              </Button>
            </Link>
          </CardContent>
        </Card>
      )}

      {/* Tabs for My Team and My Access */}
      <Tabs defaultValue="my-team" className="space-y-4">
        <TabsList>
          <TabsTrigger value="my-team" className="gap-2">
            <Users className="h-4 w-4" />
            My Team ({activeMembers.length})
          </TabsTrigger>
          <TabsTrigger value="my-access" className="gap-2">
            <Building2 className="h-4 w-4" />
            Properties I Manage ({teamAccess.length})
          </TabsTrigger>
        </TabsList>

        {/* My Team Tab */}
        <TabsContent value="my-team" className="space-y-4">
          {activeMembers.length === 0 ? (
            <Card>
              <CardContent className="flex flex-col items-center justify-center py-16">
                <Users className="h-16 w-16 text-muted-foreground/50 mb-4" />
                <h3 className="text-lg font-semibold mb-2">No team members yet</h3>
                <p className="text-muted-foreground mb-4 text-center max-w-md">
                  {isPro 
                    ? "Add admin users to help manage your properties. They can view and manage bookings and guests."
                    : "Upgrade to Professional plan to add team members who can help manage your properties."
                  }
                </p>
                {isPro ? (
                  <Button onClick={() => setDialogOpen(true)} className="rounded-full gap-2">
                    <UserPlus className="h-4 w-4" />
                    Add Team Member
                  </Button>
                ) : (
                  <Link to="/subscription">
                    <Button className="rounded-full gap-2">
                      <Crown className="h-4 w-4" />
                      Upgrade to Pro
                    </Button>
                  </Link>
                )}
              </CardContent>
            </Card>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {activeMembers.map((member) => (
                <Card key={member.id}>
                  <CardHeader className="pb-3">
                    <div className="flex items-start justify-between">
                      <div className="flex items-center gap-3">
                        <div className="w-10 h-10 rounded-full bg-primary/10 flex items-center justify-center">
                          <span className="text-primary font-semibold">
                            {member.member_name?.charAt(0)?.toUpperCase() || "A"}
                          </span>
                        </div>
                        <div>
                          <CardTitle className="text-base">{member.member_name || "Admin"}</CardTitle>
                          <CardDescription className="flex items-center gap-1">
                            <Mail className="h-3 w-3" />
                            {member.member_email}
                          </CardDescription>
                        </div>
                      </div>
                      <Button
                        variant="ghost"
                        size="icon"
                        className="text-destructive hover:text-destructive"
                        onClick={() => setRemoveConfirmId(member.id)}
                        data-testid={`remove-member-${member.id}`}
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </CardHeader>
                  <CardContent>
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <Building2 className="h-4 w-4 text-muted-foreground" />
                        <span className="text-sm">{member.property_name}</span>
                      </div>
                      <Badge variant="secondary" className="gap-1">
                        <Shield className="h-3 w-3" />
                        Admin
                      </Badge>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </TabsContent>

        {/* My Access Tab */}
        <TabsContent value="my-access" className="space-y-4">
          {teamAccess.length === 0 ? (
            <Card>
              <CardContent className="flex flex-col items-center justify-center py-16">
                <Building2 className="h-16 w-16 text-muted-foreground/50 mb-4" />
                <h3 className="text-lg font-semibold mb-2">No shared access</h3>
                <p className="text-muted-foreground text-center max-w-md">
                  You haven't been added as a team member to any other properties yet.
                </p>
              </CardContent>
            </Card>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {teamAccess.map((access) => (
                <Card key={access.id}>
                  <CardHeader>
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 rounded-lg bg-primary/10 flex items-center justify-center">
                        <Building2 className="h-5 w-5 text-primary" />
                      </div>
                      <div>
                        <CardTitle className="text-base">
                          {access.property_details?.name || access.property_name}
                        </CardTitle>
                        <CardDescription>
                          {access.property_details?.city || "Property"}
                        </CardDescription>
                      </div>
                    </div>
                  </CardHeader>
                  <CardContent>
                    <div className="flex items-center justify-between">
                      <div className="text-sm text-muted-foreground">
                        Owner: {access.owner_details?.name || "Unknown"}
                      </div>
                      <Badge variant="secondary" className="gap-1">
                        <Shield className="h-3 w-3" />
                        Admin
                      </Badge>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </TabsContent>
      </Tabs>

      {/* Remove Confirmation Dialog */}
      <AlertDialog open={!!removeConfirmId} onOpenChange={() => setRemoveConfirmId(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Remove Team Member?</AlertDialogTitle>
            <AlertDialogDescription>
              This will remove their access to your property. They will no longer be able to manage bookings or guests.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
              onClick={() => handleRemoveMember(removeConfirmId)}
            >
              Remove Member
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
};

export default Team;
