(define (domain crane-blocksworld-c4)
  (:requirements :strips :typing :negative-preconditions)
  (:types block crane table)
  (:predicates
    (clear ?b - block)
    (handempty ?c - crane)
(heavy ?b - block)
(heavy-capable ?c - crane)
(on ?b1 - block ?b2 - block)
(ontable ?b - block ?t - table)
(table-full ?t - table)
    (holding ?c - crane ?b - block)
  )

  (:action pick-up-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and
      (handempty ?c)
      (ontable ?b ?t)
      (clear ?b) ; block must be clear to be picked up
      (or (not (heavy ?b)) (heavy-capable ?c))
    )
    :effect (and
      (not (ontable ?b ?t))
      (not (handempty ?c))
      (holding ?c ?b)
      ; clear ?b remains true as nothing is on top of it
    )
  )

  (:action pick-up-from-block
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and
      (handempty ?c)
      (on ?b1 ?b2)
      (clear ?b1)
      (or (not (heavy ?b1)) (heavy-capable ?c))
    )
    :effect (and
      (not (on ?b1 ?b2))
      (clear ?b2) ; b2 becomes clear
      (not (handempty ?c))
      (holding ?c ?b1)
      ; clear ?b1 remains true
    )
  )

  (:action put-down-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and
      (holding ?c ?b)
      (not (table-full ?t))
    )
    :effect (and
      (not (holding ?c ?b))
      (handempty ?c)
      (ontable ?b ?t)
      ; clear ?b remains true
    )
  )

  (:action put-down-on-block
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and
      (holding ?c ?b1)
      (clear ?b2)
    )
    :effect (and
      (not (holding ?c ?b1))
      (handempty ?c)
      (on ?b1 ?b2)
      (not (clear ?b2)) ; b2 is no longer clear
      ; clear ?b1 remains true
    )
  )
)
