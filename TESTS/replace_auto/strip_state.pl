#!/usr/bin/perl
# nangate_replace_auto: a write_hier_state file as one written before cell
# fingerprints and areas were saved -- the same state less those two keys.
#   strip_state.pl <in.state.gz> <out.state.gz>
use Storable;
my ($in, $out) = @ARGV;
open(my $i, "-|", "gzip", "-dc", $in) or die "cannot read $in\n";
my $s = Storable::fd_retrieve($i);
close($i);
delete $s->{fprint};
delete $s->{area};
open(my $o, "|-", "gzip -1 > '$out'") or die "cannot write $out\n";
Storable::nstore_fd($s, $o);
close($o);
