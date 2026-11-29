(define (domain crane-blocksworld-c5)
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
    (supported ?b - block) ; block is on table or on another block
  )

  (:action pick-up-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and
      (handempty ?c)
      (ontable ?b ?t)
      (clear ?b)
      (supported ?b)
      (or (not (heavy ?b)) (heavy-capable ?c))
    )
    :effect (and
      (not (ontable ?b ?t))
      (not (clear ?b)) ; block is no longer clear (it's held, not truly "placed")
      (not (supported ?b))
      (not (handempty ?c))
      (holding ?c ?b)
    )
  )

  (:action pick-up-from-block
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and
      (handempty ?c)
      (on ?b1 ?b2)
      (clear ?b1)
      (supported ?b1)
      (or (not (heavy ?b1)) (heavy-capable ?c))
    )
    :effect (and
      (not (on ?b1 ?b2))
      (not (clear ?b1))
      (not (supported ?b1))
      (clear ?b2) ; b2 is now clear
      (not (handempty ?c))
      (holding ?c ?b1)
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
      (clear ?b) ; block is clear
      (supported ?b)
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
      (clear ?b1) ; b1 is clear
      (supported ?b1)
    )
  )
)
