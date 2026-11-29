(define (domain crane-blocksworld-c6)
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
    (has-space-on-table ?t - table) ; inverse of table-full
  )

  (:action pick-up-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and
      (handempty ?c)
      (ontable ?b ?t)
      (clear ?b)
      (or (not (heavy ?b)) (heavy-capable ?c))
    )
    :effect (and
      (not (ontable ?b ?t))
      (not (clear ?b))
      (not (handempty ?c))
      (holding ?c ?b)
      (has-space-on-table ?t) ; Picking up always creates space
      (not (table-full ?t)) ; Table is no longer full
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
      (not (clear ?b1))
      (clear ?b2)
      (not (handempty ?c))
      (holding ?c ?b1)
    )
  )

  (:action put-down-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and
      (holding ?c ?b)
      (has-space-on-table ?t)
    )
    :effect (and
      (not (holding ?c ?b))
      (handempty ?c)
      (ontable ?b ?t)
      (clear ?b)
      (not (has-space-on-table ?t)) ; Placing removes space
      (table-full ?t) ; Table becomes full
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
      (not (clear ?b2))
      (clear ?b1)
    )
  )
)
